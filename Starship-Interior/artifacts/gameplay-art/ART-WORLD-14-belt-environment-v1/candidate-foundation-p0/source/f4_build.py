# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574 main): ONE closed mother-rock greybox under the 砾环 base (site-local UE cm, identity instance at the
# site origin). Built as a star-shaped heightfield shell around c = (0, -10 m):
#   cut terrace   inside a rounded rectangle x +-168 m, y -160..148 m: flat cut floor at z -4.25 m (5 cm under both deck undersides: the decks sit on rock), and
#                 the approach channel |y| < 52 m cut down to z -6 m along the whole rock (approach box |y| < 45 m needs <= -5.5 m)
#   shell rims    outside the terrace an uncut rock shell rises 20-50 m (north highest, burying the lower parts of RockMain / RockB / RockC and the foot of
#                 the cut face as listed rock-to-rock joins) and rolls over to the sides; the channel keeps cutting through the east and west rims, its walls
#                 only start rising beyond |y| 52 m and reach the rim height by |y| 75 m
#   body          lumpy sides bulging out then tapering, a faceted bottom down to about -245 m (envelope -250)
# Two slots: MI_W13_RockMass (natural shell: UV0 inside a fully covered interior rectangle of the RockMain chart on the existing T_W13_BeltRock page) and
# MI_W11_CutFace (cut floor, channel walls: the installed 16 m box projection on T_W04_Rock). FBX = a copy of the frozen two-slot W04 LoaderGantry file with
# only geometry / layer arrays and Model / Geometry / Material names changed (raw = (UE.y, UE.x, UE.z), Lcl Rotation 0/0/180 like every installed W04 row).
# Checks (any failure aborts): closed manifold, envelope, budget, exact full-mesh separation from the approach box, pad box and the runtime pad, decks seated
# without contact, every installed row either clear (> 0, nothing inside) or a listed rock-to-rock join, MAIN571 installed rocks clear; the frozen MAIN572
# connectors are measured against the rock and reported (not installed, not changed). Usage: python f4_build.py <m1 dir> <t3 build dir> <c2 build dir> <out dir>
# (<c2 build dir> = output of the frozen MAIN572 source-connectors-p1/c2_build.py)
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
M1, T3, C2, OUT = sys.argv[1:5]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json'); CT = jl(CONP)
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
for m in CT['materials']: assert sha(m['source']['path']) == m['source']['sha256'], m['asset']
SRC = {os.path.basename(s['path']): s['path'] for s in CT['sources']}; PAD = jl(SRC['runtime-pad.json']); PROT = jl(SRC['protection.json']); ENV = jl(SRC['environment571.json'])
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
SCN, ROWS, GEO = G.load(M1)
ENVL = np.array(CT['main']['designEnvelopeMetres']['min']) * 100.0, np.array(CT['main']['designEnvelopeMetres']['max']) * 100.0
TEMPLATE = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx', 'SM_W04_Mine_LoaderGantry.fbx')
# ------------------------------------------------------------------ shape (metres)
CX, CY = 0.0, -10.0; J = 160; TERR = (-168.0, 168.0, -160.0, 148.0, 22.0); FLOOR, CHAN, CHW, CHT = -4.25, -6.0, 52.0, 75.0
def h2(i, j, s): x = math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453; return x - math.floor(x)
def vn2(x, y, s):
    ix, iy = math.floor(x), math.floor(y); fx, fy = x - ix, y - iy; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = h2(ix, iy, s), h2(ix + 1, iy, s), h2(ix, iy + 1, s), h2(ix + 1, iy + 1, s); return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy
def fbm(x, y, s): return sum(0.5 ** k * vn2(x * 2 ** k, y * 2 ** k, s + 17 * k) for k in range(4)) / 1.875
def ray_rect(th):
    x0, x1, y0, y1, rr = TERR; dx, dy = math.cos(th), math.sin(th)
    def inside(t):
        px, py = CX + dx * t, CY + dy * t; qx = min(max(px, x0 + rr), x1 - rr); qy = min(max(py, y0 + rr), y1 - rr)
        return x0 <= px <= x1 and y0 <= py <= y1 and math.hypot(px - qx, py - qy) <= rr + 1e-9
    lo, hi = 0.0, 400.0
    for _ in range(60): mid = (lo + hi) / 2; lo, hi = (mid, hi) if inside(mid) else (lo, mid)
    return lo
def r_out(th):
    dx, dy = math.cos(th), math.sin(th); ax = 278.0; ay = 330.0 if dy > 0 else 205.0                                  # north reaches over RockMain, south to the envelope
    r = 1.0 / math.sqrt((dx / ax) ** 2 + (dy / ay) ** 2); return r * (0.93 + 0.12 * fbm(3 * math.cos(th), 3 * math.sin(th), 5))
def rim_h(th, x, y): north = max(0.0, math.sin(th)); return 22.0 + 26.0 * north + 14.0 * (fbm(x / 70.0, y / 70.0, 11) - 0.5)
def bump(s): sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0.0), 1.0)); return sm(0.0, 0.35, s) * (1 - 0.85 * sm(0.62, 1.0, s))
def chan(y, z):
    a = abs(y)
    if a <= CHW: return min(z, CHAN)
    if a >= CHT: return z
    t = (a - CHW) / (CHT - CHW); t = t * t * (3 - 2 * t); return CHAN + (max(z, CHAN) - CHAN) * t
TH = [2 * math.pi * j / J for j in range(J)]; RT = [ray_rect(t) for t in TH]; RO = [max(r_out(t), rt + 40.0) for t, rt in zip(TH, RT)]
verts, ring_ids = [[CX, CY, CHAN if abs(CY) < CHW else FLOOR]], []
NT, NR = 12, 12
for k in range(1, NT + 1):                                                                                          # terrace rings (flat cut floor / channel)
    f = k / NT; ids = []
    for j, t in enumerate(TH):
        x, y = CX + math.cos(t) * RT[j] * f, CY + math.sin(t) * RT[j] * f; ids.append(len(verts)); verts.append([x, y, chan(y, FLOOR)])
    ring_ids.append(ids)
for k in range(1, NR + 1):                                                                                          # rim rings (uncut shell, channel cut through)
    s = k / NR; ids = []
    for j, t in enumerate(TH):
        r = RT[j] + (RO[j] - RT[j]) * s; x, y = CX + math.cos(t) * r, CY + math.sin(t) * r
        z = FLOOR + rim_h(t, x, y) * bump(s) - 18.0 * s ** 3; z += 3.0 * (fbm(x / 25.0, y / 25.0, 23) - 0.5) * bump(s); ids.append(len(verts)); verts.append([x, y, chan(y, z)])
    ring_ids.append(ids)
top_rings = len(ring_ids)
edge_z = [verts[i][2] for i in ring_ids[-1]]
for (rf, dz) in ((1.05, -38.0), (1.03, -85.0), (0.90, -140.0), (0.72, -180.0)):                                     # lumpy sides
    ids = []
    for j, t in enumerate(TH):
        r = min(RO[j] * rf * (0.96 + 0.08 * fbm(4 * math.cos(t), 4 * math.sin(t), 31 + int(-dz))), 298.0 / max(abs(math.cos(t)), 1e-6))
        x, y = CX + math.cos(t) * r, CY + math.sin(t) * r; y = min(max(y, -219.0), 329.0); x = min(max(x, -299.0), 299.0)
        z = (edge_z[j] + dz) if dz > -100 else dz + 10.0 * (fbm(x / 60.0, y / 60.0, 41) - 0.5); ids.append(len(verts)); verts.append([x, y, z])
    ring_ids.append(ids)
for f in (0.55, 0.36, 0.18):                                                                                          # faceted bottom
    ids = []
    for j, t in enumerate(TH):
        r = RO[j] * f; x, y = CX + math.cos(t) * r, CY + math.sin(t) * r
        z = -205.0 - 40.0 * (1 - f) + 12.0 * (fbm(x / 50.0, y / 50.0, 53) - 0.5); ids.append(len(verts)); verts.append([x, y, z])
    ring_ids.append(ids)
bottom = len(verts); verts.append([CX, CY, -246.0])
V = np.array(verts) * 100.0                                                                                          # cm
tris = []
for j in range(J): tris.append([0, ring_ids[0][j], ring_ids[0][(j + 1) % J]])
for a, b in zip(ring_ids, ring_ids[1:]):
    for j in range(J): j2 = (j + 1) % J; tris.append([a[j], b[j], b[j2]]); tris.append([a[j], b[j2], a[j2]])
for j in range(J): tris.append([ring_ids[-1][j], bottom, ring_ids[-1][(j + 1) % J]])
F = np.array(tris)
# orientation: outward normals (signed volume > 0 with this winding in UE-local)
def vol(F): P = V[F]; return float(np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6)
if vol(F) < 0: F = F[:, [0, 2, 1]]
assert vol(F) > 0
E = {}
for t in F:
    for i in range(3): k = tuple(sorted((int(t[i]), int(t[(i + 1) % 3])))); E[k] = E.get(k, 0) + 1
open_edges = sum(1 for v in E.values() if v != 2); assert open_edges == 0, open_edges
TR = V[F]; fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); area = np.linalg.norm(fn, axis=1); assert area.min() > 1.0, area.min(); fn /= area[:, None]
# ------------------------------------------------------------------ slots: cut surfaces (terrace + channel walls + channel through rims) vs natural shell
ring_of = np.full(len(V), -1); ring_of[0] = 0
for k, ids in enumerate(ring_ids): ring_of[ids] = k + 1
rk = ring_of[F]; tz = TR[:, :, 2]; ty = np.abs(TR[:, :, 1])
cut = ((rk.max(1) <= NT) | ((rk.max(1) <= top_rings) & (ty.max(1) < CHT * 100 + 1) & (fn[:, 2] > 0.2))) & (rk.min(1) >= 0)
SLOT = np.where(cut, 1, 0)                                                                                           # 0 = MI_W13_RockMass, 1 = MI_W11_CutFace
# ------------------------------------------------------------------ normals: flat on cut faces, smooth (area weighted) across the natural shell
VN = np.zeros_like(V)
for i in range(3): np.add.at(VN, F[~cut][:, i], fn[~cut] * area[~cut][:, None])
VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-9); NC = np.where(cut[:, None, None], np.repeat(fn[:, None, :], 3, 1), VN[F])
# ------------------------------------------------------------------ UV0
PAGE = 2048
def rockmain_rect(t3):
    C = np.load(os.path.join(t3, 'candidate-render.npz'), allow_pickle=True); sel = C['piece'] == 'SM_W04_Mine_RockMain'; U = C['uv'][sel]; px = np.stack([U[..., 0] * PAGE, (1 - U[..., 1]) * PAGE], -1)
    S = 4; Wd, Hd = PAGE // S, 1216 // S; mask = np.zeros((Hd, Wd), bool)
    for q in px / S:
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int); xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, Wd - 1) + 1), np.arange(max(y0, 0), min(y1, Hd - 1) + 1))
        c = np.stack([xs + 0.5, ys + 0.5], -1).reshape(-1, 2); D = np.array([q[1] - q[0], q[2] - q[0]]).T
        if abs(np.linalg.det(D)) < 1e-9: continue
        b = np.linalg.solve(D, (c - q[0]).T).T; ok = (b[:, 0] >= 0) & (b[:, 1] >= 0) & (b.sum(1) <= 1); mask[ys.reshape(-1)[ok], xs.reshape(-1)[ok]] = True
    er = mask.copy()
    for _ in range(3): er = er & np.roll(er, 1, 0) & np.roll(er, -1, 0) & np.roll(er, 1, 1) & np.roll(er, -1, 1)               # 12 px inset: no gutter texel reachable
    best, hgt = (0, None), np.zeros(Wd, int)
    for y in range(Hd):
        hgt = np.where(er[y], hgt + 1, 0); st = []
        for x in range(Wd + 1):
            h = hgt[x] if x < Wd else 0; s0 = x
            while st and st[-1][1] >= h:
                s0, hh = st.pop(); a = hh * (x - s0)
                if a > best[0] and min(hh, x - s0) >= 0.5 * max(hh, x - s0): best = (a, (s0 * S, (y - hh + 1) * S, (x - s0) * S, hh * S))
            st.append((s0, h))
    return best[1]
RX, RY, RW, RH = rockmain_rect(T3); lo3, hi3 = V.min(0), V.max(0)
def uv_tri(t, n, slot):
    ax = int(np.argmax(np.abs(n))); a, b = [k for k in range(3) if k != ax]
    if slot == 1: U = np.stack([t[:, a] / 1600.0, t[:, b] / 1600.0], 1); U[:, 0] -= math.floor(U[:, 0].min()); U[:, 1] -= math.floor(U[:, 1].min()); return U
    fa = (t[:, a] - lo3[a]) / (hi3[a] - lo3[a]); fb = (t[:, b] - lo3[b]) / (hi3[b] - lo3[b]); return np.stack([(RX + fa * RW) / PAGE, 1 - (RY + (1 - fb) * RH) / PAGE], 1)
UV = np.array([uv_tri(TR[i], fn[i], SLOT[i]) for i in range(len(F))])
# ------------------------------------------------------------------ FBX (two-slot template copy)
def tangent_corners(Vc, uv, Nc):
    n = len(Vc) // 3; P = Vc.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r); T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = Nc.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; return Tc.reshape(-1, 3), (np.cross(Nn, Tc) * sgn[..., None]).reshape(-1, 3)
def uniq(rows, dec=6):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
NAME = 'SM_W14_MotherRock'; RENAME = [(b'SM_W04_Mine_LoaderGantry', NAME.encode()), (b'MI_W04_GreyStructure', b'MI_W13_RockMass'), (b'MI_W04_GreyDark', b'MI_W11_CutFace')]
doc = K.read(TEMPLATE); assert sha(TEMPLATE) == 'ab21436c446111682e5e41987277359224b15d6642f3cbd1d07f7ec4a9c6fbab'
new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}
for _, nd in K.walk(new['top']):
    for i, pr in enumerate(nd.props):
        if chr(pr[0]) == 'S':
            v = K.value(pr); w = v
            for a, b in RENAME: w = w.replace(a, b)
            if w != v: nd.props[i] = K.string(w)
mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [t for t in new['top'] if t.name == 'Objects'][0].kids if x.name == 'Material']; assert mats == ['MI_W13_RockMass', 'MI_W11_CutFace'], mats
model = [x for x in [t for t in new['top'] if t.name == 'Objects'][0].kids if x.name == 'Model'][0]
for q in model.one('Properties70').kids:
    if K.value(q.props[0]) == b'Lcl Translation': assert all(abs(K.value(z)) < 1e-9 for z in q.props[4:7]), 'template has a translation'
RAW = TR[:, :, [1, 0, 2]].copy(); NRAW = NC[:, :, [1, 0, 2]].copy(); U2 = UV.copy()
for f in range(len(RAW)):
    if np.cross(RAW[f, 1] - RAW[f, 0], RAW[f, 2] - RAW[f, 0]) @ NRAW[f].mean(0) < 0: RAW[f, [1, 2]] = RAW[f, [2, 1]]; U2[f, [1, 2]] = U2[f, [2, 1]]; NRAW[f, [1, 2]] = NRAW[f, [2, 1]]
Vt, vi = uniq(RAW.reshape(-1, 3)); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1; seen, edges = set(), []
for f in range(len(RAW)):
    for i in range(3):
        a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); kk = (min(a, b), max(a, b))
        if kk not in seen: seen.add(kk); edges.append(3 * f + i)
Nt, ni = uniq(NRAW.reshape(-1, 3)); Ut, ui = uniq(U2.reshape(-1, 2), 9); TA, BA = tangent_corners(RAW.reshape(-1, 3), U2.reshape(-1, 2), NRAW.reshape(-1, 3)); g2 = geom(new)
put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi); put(g2.one('Edges'), 'i', np.array(edges, np.int32))
put(g2.one('LayerElementSmoothing').one('Smoothing'), 'i', np.where(cut, 0, 1).astype(np.int32)); ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
put(g2.one('LayerElementUV').one('UV'), 'd', Ut); put(g2.one('LayerElementUV').one('UVIndex'), 'i', ui); put(g2.one('LayerElementTangent').one('Tangents'), 'd', TA); put(g2.one('LayerElementBinormal').one('Binormals'), 'd', BA)
put(g2.one('LayerElementMaterial').one('Materials'), 'i', SLOT.astype(np.int32))
data = K.write_bytes(new); open(os.path.join(OUT, 'fbx', NAME + '.fbx'), 'wb').write(data)
# ------------------------------------------------------------------ checks
REP = {'schema': 'f4-build/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'template': {'path': rel(TEMPLATE), 'sha256': sha(TEMPLATE)}, 'mesh': {'name': NAME, 'fbx': 'fbx/%s.fbx' % NAME, 'sha256': hashlib.sha256(data).hexdigest(),
       'triangles': int(len(F)), 'vertices': int(len(Vt)), 'slots': mats, 'slotTriangles': {'MI_W13_RockMass': int((SLOT == 0).sum()), 'MI_W11_CutFace': int((SLOT == 1).sum())}, 'openEdges': open_edges, 'volumeM3': round(vol(F) / 1e6, 1),
       'boundsCm': [V.min(0).round(1).tolist(), V.max(0).round(1).tolist()], 'rockMassUvRectPx': [int(RX), int(RY), int(RW), int(RH)], 'uv0Range': [Ut.min(0).round(4).tolist(), Ut.max(0).round(4).tolist()]}}
assert np.all(V.min(0) >= ENVL[0] - 1e-6) and np.all(V.max(0) <= ENVL[1] + 1e-6), (V.min(0), V.max(0)); assert len(F) <= CT['main']['budget']['lod0TrianglesMax']
def box_tris(a, b):
    W = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[W[q[0]], W[q[i]], W[q[i + 1]]] for q in Q for i in (1, 2)])
def near(T, lo, hi, m): l2, h2_ = T.min(1), T.max(1); return np.all(l2 <= hi + m, 1) & np.all(h2_ >= lo - m, 1)
def inside_rock(P):
    out = []
    for p in P: h, _ = G.seg_hits_tri(p, p + np.array([0.013, 0.017, 1e7]), TR); out.append(int(h.sum()) % 2 == 1)
    return np.array(out)
boxes = {}
for k, bb in list(PROT['originalKeepClearCm'].items()) + [('runtimePad', {'min': PAD['boundsCm'][0], 'max': PAD['boundsCm'][1]})]:
    a, b = np.array(bb['min'], float), np.array(bb['max'], float); vin = int(np.all((V >= a) & (V <= b), 1).sum()); sub = TR[near(TR, a, b, 3000)]
    d = G.mesh_dist(sub, box_tris(a, b))[0] if len(sub) else 1e9; boxes[k] = {'verticesInside': vin, 'minDistToBoxSurfaceCm': round(d, 2), 'boxInsideRock': bool(inside_rock([(a + b) / 2])[0])}
    assert vin == 0 and d > 0 and not boxes[k]['boxInsideRock'], (k, boxes[k])
ROCKJOIN = {'belt_mine/004', 'belt_mine/005', 'belt_mine/006', 'belt_mine/007'} | {'belt_mine/%03d' % i for i in range(13, 20)}
rows = []
for iid, T in GEO.items():
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); sub = TR[near(TR, lo, hi, 5000)]
    if not len(sub): rows.append({'row': iid, 'asset': ROWS[iid]['asset'].rsplit('/', 1)[1], 'kind': 'clear', 'minDistCm': '> 5000'}); continue
    d, ia, ib, pa, pb = G.mesh_dist(sub, T); Vr = np.unique(T.reshape(-1, 3).round(3), axis=0); ins = inside_rock(Vr[np.all((Vr >= V.min(0)) & (Vr <= V.max(0)), 1)]) if d >= 0 else []
    nin = int(np.sum(ins)); touching = d <= 0 or nin > 0
    kind = ('rock-to-rock join' if iid in ROCKJOIN else 'VIOLATION') if touching else 'clear'
    rec = {'row': iid, 'asset': ROWS[iid]['asset'].rsplit('/', 1)[1], 'kind': kind, 'minDistCm': round(d, 2), 'rowVerticesInsideRock': nin, 'rowVertices': int(len(Vr)), 'pointRock': np.round(pa, 1).tolist(), 'pointRow': np.round(pb, 1).tolist()}
    if iid in ('belt_mine/008', 'belt_mine/009'): rec['kind'] = 'deck seated on the cut floor (no contact)' if not touching else 'VIOLATION'
    rows.append(rec)
bad = [r for r in rows if r['kind'] == 'VIOLATION']; assert not bad, bad
env_min = 1e18
for it in ENV['instances']: lo, hi = np.array(it['boundsUeCm'][0]), np.array(it['boundsUeCm'][1]); env_min = min(env_min, float(np.linalg.norm(np.maximum(0, np.maximum(lo - V.max(0), V.min(0) - hi)))))
assert env_min > 0
# frozen MAIN572 connectors (candidate-connectors-p1): measured, reported only
CA = jl(os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'candidate-connectors-p1', 'assembly.json')); conn = []
c2n = np.load(os.path.join(C2, 'candidate-render.npz'), allow_pickle=True); assert sorted(set(c2n['inst'].tolist())) == sorted(r['id'] for r in CA['rows'])   # c2_build.py output = the frozen rows
if True:
    for iid in sorted(set(c2n['inst'].tolist())):
        T = c2n['tris'][c2n['inst'] == iid]; lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); sub = TR[near(TR, lo, hi, 3000)]
        d = G.mesh_dist(sub, T)[0] if len(sub) else 1e9; Vr = np.unique(T.reshape(-1, 3).round(3), axis=0); nin = int(np.sum(inside_rock(Vr)))
        conn.append({'row': iid, 'minDistCm': round(d, 2), 'verticesInsideRock': nin, 'of': int(len(Vr)), 'verdict': 'conflicts with the rock (do not install with it)' if (d <= 0 or nin) else 'clear of the rock'})
REP.update({'protection': boxes, 'installedRows': sorted(rows, key=lambda r: (r['kind'] == 'clear', r['row'])), 'main571RocksMinAabbGapCm': round(env_min, 1), 'main572Connectors': conn,
            'decksSeatGapCm': {r['row']: r['minDistCm'] for r in rows if r['row'] in ('belt_mine/008', 'belt_mine/009')}, 'designEnvelopeCm': [ENVL[0].tolist(), ENVL[1].tolist()]})
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=TR, uv=UV, nrm=NC, slot=SLOT)
print('ROCK', len(F), 'tris', REP['mesh']['slotTriangles'], 'bounds m', (V.min(0) / 100).round(1), (V.max(0) / 100).round(1), 'vol m3 %.3g' % REP['mesh']['volumeM3'], 'uvrect', REP['mesh']['rockMassUvRectPx'])
print('BOXES', boxes); print('JOINS', [(r['row'][-3:], r['kind'][:12], r['minDistCm']) for r in rows if r['kind'] != 'clear']); print('DECKS', REP['decksSeatGapCm'], 'MAIN571 gap m', env_min / 100); print('MAIN572', conn)
