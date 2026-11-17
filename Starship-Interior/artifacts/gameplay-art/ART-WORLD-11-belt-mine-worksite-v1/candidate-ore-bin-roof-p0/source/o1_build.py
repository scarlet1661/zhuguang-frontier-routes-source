# ART-WORLD-11 candidate-ore-bin-roof-p0 (Claude, MAIN611, contract ART-WORLD-11-ore-bin-roof-main611.json): a sealed loading hatch built
# INSIDE the volume of the 12-sided roof of SM_W04_Mine_OreBin. Plain Python + numpy, raw-preserving FBX edit (k6_fbxio): every node, array
# and corner of the other 220 triangles is written back as it was read; only the 12 outward roof triangles are replaced.
# What is built (piece-local UE cm, all of it below the old roof planes and above the roof underside):
#   bay      a level loading bay cut into the roof slope: floor at one height, a rounded back wall towards the apex, two parallel side walls
#            that run out to nothing where the floor meets the roof slope (open front, no lip)
#   seat     a round seat ring on the bay floor (outer wall + machined top face)
#   lid      the cover resting on the seat: skirt, chamfered edge, flat top and a low raised centre
#   locks    four clamping blocks that stand on the bay floor outside the seat and reach over the lid edge; one hinge at the back
#            (two lugs, a barrel, a leaf on the lid) - the lid opens towards the back wall
# Method
#   1. bay outline F = (half disc + parallel strip) clipped by the level cut of the roof pyramid at floor height; split at the facet lines
#   2. the rest of the roof is re-triangulated facet by facet around F (ear clipping in plan); every piece lies on its own old facet plane and
#      takes the old corner normals of that facet (interpolated), so the untouched part of the roof shades as before
#   3. walls between the roof and the floor along F, floor between F and the seat ring, seat and lid as rings of one continuous surface;
#      the eight small boxes are closed solids seated 2 cm into the floor / the lid
#   4. UV0 on the installed MAIN563 page only (no new texture): roof, floor = the dark swatch of the old roof; walls = strip D; seat, blocks =
#      bare steel (strip M / metal swatch); lid = slot MI_W04_GreyStructure with the shell paint (strip U on top, plain swatch on the edge)
#   5. the first 12 new triangles take the ordinals of the 12 replaced ones, the rest are appended, so no protected triangle moves
# Usage: python o1_build.py <out dir> [hatch azimuth deg]
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from o1_common import *
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
PAR = {'azimuthDeg': -15.0,            # where the bay opens (downhill direction), measured like the facet azimuths
       'hatchAxisRadius': 420.0,       # hatch centre from the roof axis
       'bayHalfWidth': 230.0,          # half width of the bay; also the radius of its rounded back
       'bayBackShift': 20.0,           # the back arc is centred this far uphill of the hatch centre
       'openEdgeBeyondHatch': 280.0,   # the floor meets the roof slope this far downhill of the hatch centre (sets the floor height)
       'ringSides': 24,
       'profile': [[172.0, 0.0], [172.0, 16.0], [156.0, 16.0], [156.0, 30.0], [144.0, 38.0], [60.0, 38.0], [50.0, 44.0]],   # radius, height above the floor
       'locks': {'anglesDeg': [45.0, 135.0, 225.0, 315.0], 'radial': [146.0, 186.0], 'halfWidth': 8.0, 'z': [-2.0, 44.0]},
       'hinge': {'angleDeg': 180.0, 'lugs': {'radial': [150.0, 206.0], 'offset': [25.0, 35.0], 'z': [-2.0, 48.0]}, 'barrel': {'radial': [186.0, 200.0], 'half': 38.0, 'z': [30.0, 44.0]}, 'leaf': {'radial': [120.0, 190.0], 'half': 22.0, 'z': [34.0, 42.0]}}}
if len(sys.argv) > 2: PAR['azimuthDeg'] = float(sys.argv[2])
R = Bin(SRC); NFS = len(R.TRI); assert NFS == CON['geometry']['baselineTriangles'] and R.slots == [m['slot'] for m in CON['materials']]
# ---------------------------------------------------------------- the old roof: apex, rim, facet -> source face
SECT = {}
for f in ROOF:
    ids = R.TRI[f]; P3 = ue(R.VR[ids]); Nn = ue(R.NT[R.NI[f]]); rr = np.hypot(P3[:, 0], P3[:, 1]); ia = int(np.argmin(rr)); assert rr[ia] < 1e-6 and abs(P3[ia, 2] - APEX_Z) < 1e-6
    rim = [i for i in range(3) if i != ia]; js = [int(round(math.degrees(math.atan2(P3[i, 1], P3[i, 0])) / 30.0)) % 12 for i in rim]; assert all(abs(rr[i] - RIM_R) < 1e-3 and abs(P3[i, 2] - RIM_Z) < 1e-6 for i in rim)
    if (js[0] + 1) % 12 == js[1]: k, lo, hi = js[0], rim[0], rim[1]
    else: assert (js[1] + 1) % 12 == js[0]; k, lo, hi = js[1], rim[1], rim[0]
    SECT[k] = {'face': f, 'A': (int(ids[ia]), P3[ia], Nn[ia]), 'lo': (int(ids[lo]), P3[lo], Nn[lo]), 'hi': (int(ids[hi]), P3[hi], Nn[hi])}
assert sorted(SECT) == list(range(12)) and len({SECT[k]['A'][0] for k in SECT}) == 1 and all(SECT[k]['hi'][0] == SECT[(k + 1) % 12]['lo'][0] for k in SECT)
def n_src(k, p):                                                 # the old corner normals of facet k, interpolated at plan point p
    S = SECT[k]; M = np.array([S['lo'][1][:2], S['hi'][1][:2]]).T; wl, wh = np.linalg.solve(M, np.asarray(p)[:2]); n = (1 - wl - wh) * S['A'][2] + wl * S['lo'][2] + wh * S['hi'][2]; return n / np.linalg.norm(n)
POS = {'A': SECT[0]['A'][1]}; SRCV = {'A': SECT[0]['A'][0]}
for k in range(12): POS[('R', k)] = SECT[k]['lo'][1]; SRCV[('R', k)] = SECT[k]['lo'][0]
XY = lambda key: POS[key][:2]
FACES = []                                                       # [keys(3), normals(3,3), uv(3,2), slot, zone, source face or -1]
def add(keys, nref, nrm, uv, slot, zone, src=-1):
    a, b, c = (POS[k] for k in keys); cr = np.cross(b - a, c - a); assert np.linalg.norm(cr) > 2e-4, (zone, keys, np.linalg.norm(cr)); nrm = np.asarray(nrm, float); nrm = np.tile(nrm, (3, 1)) if nrm.ndim == 1 else nrm; uv = np.asarray(uv, float)
    if cr @ np.asarray(nref) < 0: keys = [keys[0], keys[2], keys[1]]; nrm = nrm[[0, 2, 1]]; uv = uv[[0, 2, 1]]
    FACES.append([list(keys), nrm / np.linalg.norm(nrm, axis=1)[:, None], uv, slot, zone, src])
# ---------------------------------------------------------------- UV0 on the installed page (m1_layout.json)
SWX = {k: v + LAY['swatchWidth'] / 2.0 for k, v in LAY['swatches'].items()}; SWR = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2.0; ST = LAY['strips']
def sw(name, a, b): return px(SWX[name] + 0.002 * a, SWR + 0.002 * b)                         # a, b in cm: a few texels inside one flat swatch
def strip(key, s, t): r0, r1 = ST[key]['rows']; return np.array([s / ST[key]['periodCm'], 1.0 - (r0 + 0.5 + min(max(t, 0.0), 1.0) * (r1 - r0 - 1)) / N_PAGE])
def strip_u(p, y0): r0, r1 = ST['U']['rows']; return np.array([p[0] / ST['U']['periodCm'], 1.0 - min(r0 + 0.5 + (p[1] - y0) / (ST['U']['heightCm'] / (r1 - r0 + 1.0)), r1 + 0.5) / N_PAGE])
DARK, SHELL = R.slots.index('MI_W04_GreyDark'), R.slots.index('MI_W04_GreyStructure')
# ---------------------------------------------------------------- 1. bay outline in plan
th = math.radians(PAR['azimuthDeg']); EU = np.array([math.cos(th), math.sin(th)]); EV = np.array([-math.sin(th), math.cos(th)]); CH = PAR['hatchAxisRadius'] * EU; CB = CH - PAR['bayBackShift'] * EU; W = PAR['bayHalfWidth']
ZS = h_roof(CH + PAR['openEdgeBeyondHatch'] * EU); RV = (APEX_Z - ZS) / (G * math.cos(math.radians(15.0)))
CUT = [RV * np.array([math.cos(math.radians(30.0 * j)), math.sin(math.radians(30.0 * j))]) for j in range(12)]              # level cut of the pyramid at floor height
F0 = [CB + W * (math.cos(math.radians(a)) * EU + math.sin(math.radians(a)) * EV) for a in range(90, 271, 20)] + [CB + 1500.0 * EU - W * EV, CB + 1500.0 * EU + W * EV]
def clip(poly, cpoly):
    out = [np.asarray(p, float) for p in poly]
    for i in range(len(cpoly)):
        a, b = cpoly[i], cpoly[(i + 1) % len(cpoly)]; inp, out = out, []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): out.append(p + (q - p) * sp / (sp - sq))
    res = []
    for p in out:
        if not res or np.linalg.norm(p - res[-1]) > 1e-7: res.append(p)
    if np.linalg.norm(res[0] - res[-1]) < 1e-7: res.pop()
    return res
F = clip(F0, CUT); LOOP = []
for i in range(len(F)):                                          # split every outline edge where it crosses a facet line (ray at 30 deg x j)
    p, q = F[i], F[(i + 1) % len(F)]; cuts = []
    for j in range(12):
        d = np.array([math.cos(math.radians(30.0 * j)), math.sin(math.radians(30.0 * j))]); den = d[0] * (p[1] - q[1]) - d[1] * (p[0] - q[0])
        if abs(den) < 1e-12: continue
        t = (d[0] * p[1] - d[1] * p[0]) / den; x = p + t * (q - p)
        if 1e-7 < t < 1 - 1e-7 and x @ d > 0: cuts.append((t, x))
    LOOP.append(p); LOOP += [x for t, x in sorted(cuts, key=lambda c: c[0])]
FINE = []                                                        # no outline edge may span more than 12 deg seen from the hatch centre (the floor is zipped to the seat ring by angle)
for i in range(len(LOOP)):
    p, q = LOOP[i], LOOP[(i + 1) % len(LOOP)]; a, b = p - CH, q - CH; span = math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))))); n = max(1, int(math.ceil(span / 12.0)))
    FINE += [p + (q - p) * m / n for m in range(n)]
LOOP = FINE
NL = len(LOOP); area2 = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); assert sum(area2(LOOP[0], LOOP[i], LOOP[i + 1]) for i in range(1, NL - 1)) > 0
DA = [((math.degrees(math.atan2(p[1], p[0])) - PAR['azimuthDeg'] + 180.0) % 360.0) - 180.0 for p in LOOP]; WALL = []
for i, p in enumerate(LOOP):
    hz = h_roof(p); wall = hz - ZS; assert wall > -1e-6, (i, wall); wall = wall if wall > 1e-6 else 0.0; WALL.append(wall); POS[('L', i)] = np.array([p[0], p[1], ZS])
    if wall > 0: POS[('T', i)] = np.array([p[0], p[1], hz])
top = lambda i: ('T', i) if WALL[i] > 0 else ('L', i)
i1, i2 = int(np.argmin(DA)), int(np.argmax(DA)); cyc = lambda a, b: [(a + s) % NL for s in range(((b - a) % NL) + 1)]; cx, cy = cyc(i1, i2), cyc(i2, i1)
rad = lambda idx: float(np.mean([np.linalg.norm(LOOP[i]) for i in idx])); CIN, COUT = (cx, cy) if rad(cx) < rad(cy) else (cy, cx)
CIN = sorted(CIN, key=lambda i: DA[i]); COUT = sorted(COUT, key=lambda i: DA[i]); assert all(DA[b] - DA[a] > 1e-9 for ch in (CIN, COUT) for a, b in zip(ch, ch[1:])), 'the outline is not monotone in azimuth'
# ---------------------------------------------------------------- 2. the rest of the roof, facet by facet
def ear_clip(poly):
    poly = list(poly); out = []
    def inside(m, a, b, c): return area2(a, b, m) > -1e-9 and area2(b, c, m) > -1e-9 and area2(c, a, m) > -1e-9
    def minang(a, b, c):
        e = [b - a, c - b, a - c]; l = [np.linalg.norm(x) for x in e]; return min(math.acos(max(-1.0, min(1.0, float(-(e[i] @ e[i - 1]) / (l[i] * l[i - 1]))))) for i in range(3))
    while len(poly) > 3:
        best = None
        for i in range(len(poly)):
            p, v, q = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]; a, b, c = XY(p), XY(v), XY(q)
            if area2(a, b, c) <= 1e-7: continue
            if any(inside(XY(m), a, b, c) for m in poly if m not in (p, v, q)): continue
            g = minang(a, b, c)
            if best is None or g > best[0]: best = (g, i)
        assert best is not None, ('ear clipping stalled', poly); i = best[1]; out.append((poly[i - 1], poly[i], poly[(i + 1) % len(poly)])); poly.pop(i)
    out.append(tuple(poly)); return out
uv_roof = lambda p: sw('dark', p[0], p[1])
d_lo, d_hi = DA[i1], DA[i2]; ROOFPOLY = {}
for k in range(12):
    a0 = ((30.0 * k - PAR['azimuthDeg'] + 180.0) % 360.0) - 180.0; a1 = a0 + 30.0; A_, R0, R1 = 'A', ('R', k), ('R', (k + 1) % 12); eps = 1e-7
    if a1 > 180.0 + eps and d_lo < a1 - 360.0: a0 -= 360.0; a1 -= 360.0                                    # the facet that straddles the cut of the unwrapped azimuth
    inn = [top(i) for i in CIN if a0 - eps <= DA[i] <= a1 + eps]; outc = [top(i) for i in COUT if a0 - eps <= DA[i] <= a1 + eps]
    if a1 <= d_lo + eps or a0 >= d_hi - eps: polys = [[A_, R0, R1]]
    elif a0 >= d_lo - eps and a1 <= d_hi + eps: polys = [[A_] + inn, [R0, R1] + outc[::-1]]                  # the bay crosses the whole facet: apex part and rim part
    elif a0 < d_lo and a1 <= d_hi + eps: polys = [[A_, R0, R1] + outc[::-1] + [x for x in inn if x != outc[0]]]
    elif a0 >= d_lo - eps and a1 > d_hi: polys = [[A_] + inn + [x for x in outc[::-1] if x != inn[-1]] + [R0, R1]]
    else: raise AssertionError('the bay lies inside one facet')
    ROOFPOLY[k] = polys
    for poly in polys:
        assert len(set(poly)) == len(poly), poly
        for t in ear_clip(poly): add(t, (0, 0, 1), [n_src(k, POS[x]) for x in t], [uv_roof(POS[x]) for x in t], DARK, 'roof', SECT[k]['face'])
        for x in poly: assert abs(POS[x][2] - h_facet(k, POS[x])) < (1e-3 if x[0] == 'R' else 1e-6) or x[0] == 'L', (k, x)             # the stored rim corners are float32 values
# ---------------------------------------------------------------- 3. bay walls
edn = []
for i in range(NL): p, q = LOOP[i], LOOP[(i + 1) % NL]; e = q - p; edn.append(np.array([-e[1], e[0], 0.0]) / np.linalg.norm(e))          # inward normal of edge i -> i+1
cum = np.concatenate([[0.0], np.cumsum([np.linalg.norm(LOOP[(i + 1) % NL] - LOOP[i]) for i in range(NL)])]); HMAX = max(WALL)
def wall_n(i, e):                                                # corner normal at outline vertex i on edge e: smooth round the back arc, hard at real corners
    o = (e - 1) % NL if e == i else (e + 1) % NL
    n = edn[e] + edn[o]; return n / np.linalg.norm(n) if edn[e] @ edn[o] > math.cos(math.radians(25.0)) else edn[e]
for i in range(NL):
    j = (i + 1) % NL
    if WALL[i] == 0 and WALL[j] == 0: continue
    uvw = lambda key, s: strip('D', s, 1.0 - (POS[key][2] - ZS) / HMAX); ni, nj = wall_n(i, i), wall_n(j, i); si, sj = cum[i], cum[i + 1]
    if WALL[i] > 0 and WALL[j] > 0:
        add([('L', i), ('L', j), ('T', j)], edn[i], [ni, nj, nj], [uvw(('L', i), si), uvw(('L', j), sj), uvw(('T', j), sj)], DARK, 'wall'); add([('L', i), ('T', j), ('T', i)], edn[i], [ni, nj, ni], [uvw(('L', i), si), uvw(('T', j), sj), uvw(('T', i), si)], DARK, 'wall')
    elif WALL[j] > 0: add([('L', i), ('L', j), ('T', j)], edn[i], [ni, nj, nj], [uvw(('L', i), si), uvw(('L', j), sj), uvw(('T', j), sj)], DARK, 'wall')
    else: add([('L', i), ('L', j), ('T', i)], edn[i], [ni, nj, ni], [uvw(('L', i), si), uvw(('L', j), sj), uvw(('T', i), si)], DARK, 'wall')
# ---------------------------------------------------------------- 4. floor, seat and lid as rings about the hatch centre
NS = PAR['ringSides']; PROF = PAR['profile']; UP = np.array([0.0, 0.0, 1.0]); e3 = lambda v: np.array([v[0], v[1], 0.0]); ringdir = lambda j: math.cos(2 * math.pi * j / NS) * EU + math.sin(2 * math.pi * j / NS) * EV
for r_, (rho, dz) in enumerate(PROF):
    for j in range(NS): d = ringdir(j); POS[('H', r_, j)] = np.array([CH[0] + rho * d[0], CH[1] + rho * d[1], ZS + dz])
POS[('H', 'c')] = np.array([CH[0], CH[1], ZS + PROF[-1][1]])
angc = lambda p: math.atan2((p[:2] - CH) @ EV, (p[:2] - CH) @ EU); O = [('L', i) for i in range(NL)]; I0 = [('H', 0, j) for j in range(NS)]
o0 = int(np.argmin([angc(POS[x]) for x in O])); O = O[o0:] + O[:o0]; j0 = int(np.argmin([angc(POS[x]) for x in I0])); I0 = I0[j0:] + I0[:j0]
ao = [angc(POS[x]) for x in O] + [angc(POS[O[0]]) + 2 * math.pi]; ai = [angc(POS[x]) for x in I0] + [angc(POS[I0[0]]) + 2 * math.pi]; assert all(b > a for a, b in zip(ao, ao[1:])) and all(b > a for a, b in zip(ai, ai[1:]))
i = j = 0; uv_floor = lambda p: sw('dark', p[0], p[1])
while i < NL or j < NS:
    if i < NL and (j == NS or ao[i + 1] <= ai[j + 1]): t = [O[i], O[(i + 1) % NL], I0[j % NS]]; i += 1
    else: t = [O[i % NL], I0[(j + 1) % NS], I0[j % NS]]; j += 1
    assert area2(XY(t[0]), XY(t[1]), XY(t[2])) > 1e-3, ('the floor zip folded', t); add(t, UP, UP, [uv_floor(POS[x]) for x in t], DARK, 'floor')
SEG = [('seat-wall', DARK, 'M'), ('seat-top', DARK, 'M'), ('lid-skirt', SHELL, 'P'), ('lid-chamfer', SHELL, 'P'), ('lid-top', SHELL, 'U'), ('lid-crown-chamfer', SHELL, 'P')]; LIDY0 = CH[1] - PROF[3][0]
for s_, (zone, slot, kind) in enumerate(SEG):
    (ra, za), (rb, zb) = PROF[s_], PROF[s_ + 1]; L = math.hypot(rb - ra, zb - za); nr, nu = (zb - za) / L, -(rb - ra) / L; rm = (ra + rb) / 2.0
    for j in range(NS):
        ks = [('H', s_, j), ('H', s_, (j + 1) % NS), ('H', s_ + 1, (j + 1) % NS), ('H', s_ + 1, j)]; al = [2 * math.pi * j / NS, 2 * math.pi * (j + 1) / NS]; nn = [nr * e3(ringdir(j)) + nu * UP, nr * e3(ringdir(j + 1)) + nu * UP]; N4 = [nn[0], nn[1], nn[1], nn[0]]
        if kind == 'M': U4 = [strip('M', rm * al[0], 0.0), strip('M', rm * al[1], 0.0), strip('M', rm * al[1], 1.0), strip('M', rm * al[0], 1.0)]
        elif kind == 'P': U4 = [sw('shellplain', rm * al[0] - rm * math.pi, 0.0), sw('shellplain', rm * al[1] - rm * math.pi, 0.0), sw('shellplain', rm * al[1] - rm * math.pi, L), sw('shellplain', rm * al[0] - rm * math.pi, L)]
        else: U4 = [strip_u(POS[x], LIDY0) for x in ks]
        nref = nn[0] + nn[1]
        for tri in ((0, 1, 2), (0, 2, 3)): add([ks[x] for x in tri], nref, [N4[x] for x in tri], [U4[x] for x in tri], slot, zone)
for j in range(NS): t = [('H', 'c'), ('H', len(PROF) - 1, j), ('H', len(PROF) - 1, (j + 1) % NS)]; add(t, UP, UP, [strip_u(POS[x], LIDY0) for x in t], SHELL, 'lid-crown')
# ---------------------------------------------------------------- 5. clamping blocks and hinge: closed boxes seated into the floor / the lid
NBOX = [0]
def box(ang_deg, a, b, z, zone, swatch):
    a_ = math.radians(ang_deg); e1 = math.cos(a_) * EU + math.sin(a_) * EV; e2 = -math.sin(a_) * EU + math.cos(a_) * EV; bid = NBOX[0]; NBOX[0] += 1
    def pt(ia, ib, iz): key = ('B', bid, ia, ib, iz); xy = CH + a[ia] * e1 + b[ib] * e2; POS[key] = np.array([xy[0], xy[1], ZS + z[iz]]); return key
    Kc = {(ia, ib, iz): pt(ia, ib, iz) for ia in (0, 1) for ib in (0, 1) for iz in (0, 1)}
    quads = [((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1), e3(e1)), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), -e3(e1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0), e3(e2)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), -e3(e2)),
             ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), UP), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0), -UP)]
    for q in quads:
        n = q[4]; ks = [Kc[c] for c in q[:4]]; ax = [e3(e1), e3(e2), UP]; ia_, ib_ = [m for m in range(3) if abs(ax[m] @ n) < 0.5]; o = POS[Kc[(0, 0, 0)]]; U4 = [sw(swatch, (POS[x] - o) @ ax[ia_], (POS[x] - o) @ ax[ib_]) for x in ks]
        for tri in ((0, 1, 2), (0, 2, 3)): add([ks[x] for x in tri], n, n, [U4[x] for x in tri], DARK, zone)
LK = PAR['locks']
for ang in LK['anglesDeg']: box(ang, LK['radial'], [-LK['halfWidth'], LK['halfWidth']], LK['z'], 'lock', 'metal')
HG = PAR['hinge']
for sgn in (1, -1): box(HG['angleDeg'], HG['lugs']['radial'], sorted([sgn * HG['lugs']['offset'][0], sgn * HG['lugs']['offset'][1]]), HG['lugs']['z'], 'hinge-lug', 'dark')
box(HG['angleDeg'], HG['barrel']['radial'], [-HG['barrel']['half'], HG['barrel']['half']], HG['barrel']['z'], 'hinge-barrel', 'metal'); box(HG['angleDeg'], HG['leaf']['radial'], [-HG['leaf']['half'], HG['leaf']['half']], HG['leaf']['z'], 'hinge-leaf', 'dark')
# ---------------------------------------------------------------- everything stays inside the old roof volume
used = sorted({k for fc in FACES for k in fc[0]}, key=repr); room = {k: h_roof(POS[k]) - POS[k][2] for k in used if k not in SRCV}; worst = min(room, key=room.get)
assert room[worst] > -1e-6 and min(POS[k][2] for k in room) > RIM_Z, ('outside the roof volume', worst, room[worst])                 # apex and rim are the old corners themselves
# ---------------------------------------------------------------- 6. write back (raw frame)
N = len(FACES); NFN = NFS - 12 + N; ordn = ROOF + list(range(NFS, NFS + N - 12)); assert N >= 12
NEWV = {}; vadd = []
for k in used:
    if k in SRCV: NEWV[k] = SRCV[k]
    else: NEWV[k] = len(R.VR) + len(vadd); vadd.append(ue(POS[k]))
def table(base, rows, dec=9):
    tab = {}; add_ = []; ix = []
    for r_ in np.asarray(rows).round(dec):
        key = tuple(float(x) + 0.0 for x in r_)
        if key not in tab: tab[key] = len(base) + len(add_); add_.append(key)
        ix.append(tab[key])
    return np.array(add_, float).reshape(-1, np.asarray(rows).shape[1]), np.array(ix, np.int64)
RAWP = np.array([[ue(POS[k]) for k in fc[0]] for fc in FACES]); RAWN = np.array([ue(fc[1]) for fc in FACES]); UVC = np.array([fc[2] for fc in FACES]); KEYS = [list(fc[0]) for fc in FACES]
for f in range(N):                                               # source convention of the 12 replaced faces: raw winding along the raw normal
    if np.cross(RAWP[f, 1] - RAWP[f, 0], RAWP[f, 2] - RAWP[f, 0]) @ RAWN[f].sum(0) < 0: RAWP[f, [1, 2]] = RAWP[f, [2, 1]]; RAWN[f, [1, 2]] = RAWN[f, [2, 1]]; UVC[f, [1, 2]] = UVC[f, [2, 1]]; KEYS[f][1], KEYS[f][2] = KEYS[f][2], KEYS[f][1]
sgs = [float(np.cross(R.VR[R.TRI[f, 1]] - R.VR[R.TRI[f, 0]], R.VR[R.TRI[f, 2]] - R.VR[R.TRI[f, 0]]) @ R.NT[R.NI[f]].sum(0)) for f in ROOF]; assert all(x > 0 for x in sgs)
nadd, nix = table(R.NT, RAWN.reshape(-1, 3)); uadd, uix = table(R.UT, UVC.reshape(-1, 2))
e1 = RAWP[:, 1] - RAWP[:, 0]; e2 = RAWP[:, 2] - RAWP[:, 0]; d1 = UVC[:, 1] - UVC[:, 0]; d2 = UVC[:, 2] - UVC[:, 0]; rdet = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; assert np.abs(rdet).min() > 1e-18, ('degenerate UV', FACES[int(np.argmin(np.abs(rdet)))][4])
Tt = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / rdet[:, None]; Bt = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / rdet[:, None]; Tc = np.repeat(Tt[:, None], 3, 1); Tc = Tc - (Tc * RAWN).sum(-1, keepdims=True) * RAWN; Tc /= np.linalg.norm(Tc, axis=-1, keepdims=True)
sg_ = np.sign((np.cross(RAWN, Tc) * np.repeat(Bt[:, None], 3, 1)).sum(-1)); sg_[sg_ == 0] = 1; Bc = np.cross(RAWN, Tc) * sg_[..., None]
ext = lambda a, shape: np.concatenate([a, np.zeros((N - 12,) + shape, a.dtype)])
PV = ext(R.TRI.copy(), (3,)); NI2 = ext(R.NI.copy(), (3,)); UI2 = ext(R.UI.copy(), (3,)); TAN2 = ext(R.TAN.copy(), (3, 3)); BIN2 = ext(R.BIN.copy(), (3, 3)); MAT2 = ext(R.MAT.copy(), ()); SMO2 = ext(R.SMO.copy(), ())
for i in range(N): o = ordn[i]; PV[o] = [NEWV[k] for k in KEYS[i]]; NI2[o] = nix[3 * i:3 * i + 3]; UI2[o] = uix[3 * i:3 * i + 3]; TAN2[o] = Tc[i]; BIN2[o] = Bc[i]; MAT2[o] = FACES[i][3]; SMO2[o] = 1
def edges_of(tri):                                               # exporter rule: first corner that starts each undirected edge
    seen = set(); out = []
    for f in range(len(tri)):
        for j in range(3):
            e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
edge_rule = bool(np.array_equal(np.sort(edges_of(R.TRI)), np.sort(R.EDG)))
new = {'version': R.doc['version'], 'top': [K.clone(nd) for nd in R.doc['top']], 'footId': R.doc['footId']}; g = geometry(new); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
pvi = PV.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', np.concatenate([R.VR, np.array(vadd).reshape(-1, 3)])); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(PV))
ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', np.concatenate([R.NT, nadd])); put(ln.one('NormalsIndex'), 'i', NI2.astype(np.int32))
lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', np.concatenate([R.UT, uadd])); put(lu.one('UVIndex'), 'i', UI2.astype(np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN2); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN2); put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT2.astype(np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMO2.astype(np.int32))
FBXO = os.path.join(OUT, 'fbx', 'SM_W04_Mine_OreBin.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
# ---------------------------------------------------------------- report
zc = {}; areas = np.linalg.norm(np.cross(RAWP[:, 1] - RAWP[:, 0], RAWP[:, 2] - RAWP[:, 0]), axis=1) / 2
for fc in FACES: zc[fc[4]] = zc.get(fc[4], 0) + 1
rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
REP = {'task': 'MAIN611', 'source': {'path': rel(SRC), 'sha256': sha(SRC)}, 'candidate': {'fbx': 'fbx/SM_W04_Mine_OreBin.fbx', 'sha256': sha(FBXO)}, 'slots': R.slots,
       'triangles': {'source': NFS, 'candidate': NFN, 'replacedRoofTriangles': 12, 'newTriangles': N, 'byZone': zc, 'bySlot': {R.slots[s]: int(sum(1 for fc in FACES if fc[3] == s)) for s in (0, 1)}},
       'ordinals': {'replacedInPlace': ROOF, 'appendedRangeInclusive': [NFS, NFS + N - 13], 'rule': 'the first 12 new triangles take the ordinals of the 12 replaced ones; every protected triangle keeps its ordinal'},
       'vertices': {'source': len(R.VR), 'candidate': len(R.VR) + len(vadd), 'apexVertexId': SRCV['A'], 'rimVertexIds': [SRCV[('R', k)] for k in range(12)], 'note': 'apex and rim keep their source vertex ids and positions'},
       'parameters': PAR,
       'derived': {'floorZ': round(ZS, 3), 'hatchCentre': [round(float(CH[0]), 3), round(float(CH[1]), 3)], 'backWallMaxHeight': round(HMAX, 2), 'outlineVertices': NL, 'openFrontVertices': int(sum(1 for w in WALL if w == 0)),
                   'floorAboveRoofUnderside': round(ZS - RIM_Z, 2), 'lidTopAboveFloor': PROF[4][1], 'highestNewPointAboveFloor': round(max(POS[k][2] for k in used if k[0] in ('H', 'B')) - ZS, 2),
                   'leastRoomUnderTheOldRoofPlanes': {'cm': round(float(min(v for k, v in room.items() if k[0] in ('H', 'B'))), 2), 'zoneOf': repr(min((k for k in room if k[0] in ('H', 'B')), key=room.get))}},
       'layers': {'normals': 'roof pieces: old facet corner normals interpolated; walls smooth round the back arc; rings smooth round the axis of the hatch; boxes flat', 'uv0': 'installed MAIN563 page (m1_layout.json), no new texture',
                  'tangents': 'MAIN563 rule per corner', 'smoothing': 1, 'edgesArray': 'regenerated by the exporter rule (first corner of each undirected edge); the same rule reproduces the source array as a set: %s' % edge_rule},
       'surface': {'minTriangleAreaCm2': float('%.3g' % areas.min())}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'task': 'MAIN611', 'indices': 'zero-based triangle ordinals of the FBX PolygonVertexIndex', 'replacedSourceTriangles': ROOF, 'protectedSourceTriangles': [f for f in range(NFS) if f not in ROOF],
           'newTriangles': [{'ordinal': int(ordn[i]), 'zone': fc[4], 'slot': R.slots[fc[3]], 'onSourceTriangle': int(fc[5])} for i, fc in enumerate(FACES)]},
          open(os.path.join(OUT, 'data', 'changed-faces.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
print('O1_BUILD', REP['candidate']['sha256'][:12], 'az', PAR['azimuthDeg'], 'tris', NFN, 'new', N, zc, 'floor z', round(ZS, 1), 'back wall', round(HMAX, 1), 'outline', NL, 'least room', REP['derived']['leastRoomUnderTheOldRoofPlanes'], 'edge rule', edge_rule)
