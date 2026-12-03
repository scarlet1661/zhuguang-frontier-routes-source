# TL26 duty observation-window lining study (Claude): A / B linings of the starboard duty window behind the duty console, over the current cumulative ship
# (candidate-duty-seat-b pieces: Interior_Crew 117e231e, Interior_Sample ce54238f). Only SM_TL26_Interior_Crew gains faces; nothing is dropped, Hull_Crew and Glass untouched.
#
# Now: the cabin liner (Interior_Crew 'liner', 14 cm inside the hull shell) has a plain cut x 440..600 between its sill edge (z 34.27) and head edge (z 183). The cut is closed by
#   Hull_Crew reveal_duty_starboard (dark 'gasket' zone): ten flat faces from the liner edge to the shell; the pane sits at mid depth (7 cm behind the liner edge, all round).
#   The console top (z 73..76) stands 22 cm in front of the wall; its fore end strut (x 595.6..596.8) is let 0.25 into the liner at z 16..30.6, just under the sill.
# Wall coordinates: the wall around the window is an extrusion along x of the liner polyline (y, z); s = arc length up that polyline from the floor (s 0 at z 0),
#   h = depth along the liner-to-glass direction D(s) (|D| = 7 at every profile vertex; h < 0 = into the room). W(x, s, h) maps to UE cm. Faces are cut at the facet kinks so flat parts stay flat.
#   The window opening is x 440..600, s 36.55..190.06; both linings put their return 0.1 inside the reveal (the old dark reveal stays behind as the last 0.4 cm before the glass);
#   nothing touches the liner (0.02 hairline).
# A  one continuous folded sheet (liner colour), 1.0 off the wall: from the floor up under the window, round a 1.0-radius fold into the sill return, the sill return turns into the jamb
#    returns through 1.5 cm corner radii, round the head; 10 cm flanges on the side walls and over the head. No seams, no visible fixings. The console fore strut passes through a slot
#    in the sheet and is clamped by two pads with four screws (the console must be unbolted there before the sheet comes off).
# B  segmented removable clamp frames (liner_tech): L-section bars 5 cm face x 1.2 proud, each with its own return leg and a gasket tip on the glass; sill and head in two segments,
#    each jamb in three (one per wall facet), graphite corner blocks; screws every <= 22 cm. The sill run stops either side of the console fore strut (the strut lands on the wall
#    between segment and corner block). Under the window a separate cover panel (four quarter-turn fasteners) between the console's feet.
# Usage: python -B ow_layout.py <base pieces.npz> <out dir>  -> <out>/<tag>/data/pieces.npz for OWA OWB, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
NPZ, OUT = sys.argv[1:3]; D0 = dict(np.load(NPZ)); part = D0['part'].astype(str); piece = D0['piece'].astype(str); zone = D0['zone'].astype(str); n_ = D0['n']; pts = D0['pts']; off = np.r_[0, np.cumsum(n_)]
IC = 'SM_TL26_Interior_Crew'
LV = np.array([[-93.39, 0.0], [-80.68, 34.27], [-74.0, 85.0], [-80.68, 135.73], [-100.26, 183.0], [-115.03, 205.0]])
GV = np.array([[-73.92, 32.46], [-67.0, 85.0], [-73.92, 137.54], [-94.2, 186.5]])
SK = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(LV, axis=0), axis=1))]; DV = GV - LV[1:5]; KINK = SK[1:5]
S_SILL, S_HEAD, XA, XF = SK[1], SK[4], 440.0, 600.0
def W(x, s, h):
    y, z = np.interp(s, SK, LV[:, 0]), np.interp(s, SK, LV[:, 1]); dy, dz = np.interp(s, KINK, DV[:, 0]) / 7.0, np.interp(s, KINK, DV[:, 1]) / 7.0
    return np.array([x, y + h * dy, z + h * dz], float)
# the base matches: liner faces around the window lie on LV, reveal / pane on LV -> GV
for f in np.flatnonzero((piece == 'liner') & (part == IC)):
    P = pts[off[f]:off[f + 1]]
    if P[:, 0].min() >= 300 and P[:, 0].max() <= 740 and P[:, 2].min() >= -0.01 and P[:, 2].max() <= 205.01 and P[:, 1].max() > -116:
        for p in P: assert min(np.hypot(*(p[1:] - LV).T)) < 0.02, p
for k in range(4): assert np.allclose(W(500.0, SK[k + 1], 7.0)[1:], GV[k], atol=1e-6)
F_ = []
def nrm(P):
    v = np.zeros(3)
    for i in range(len(P)): v += np.cross(P[i], P[(i + 1) % len(P)])
    return v
def split_s(poly, k):
    lo, hi, cur = [], [], poly
    for i in range(len(cur)):
        a, b = cur[i], cur[(i + 1) % len(cur)]; da, db = a[1] - k, b[1] - k
        if da <= 1e-9: lo.append(a)
        if da >= -1e-9: hi.append(a)
        if (da < -1e-9 and db > 1e-9) or (da > 1e-9 and db < -1e-9):
            q = a + (b - a) * (da / (da - db)); lo.append(q); hi.append(q)
    return [p for p in (lo, hi) if len(p) >= 3]
def kinks(poly):
    polys = [np.array(poly, float)]
    for k in KINK:
        nxt = []
        for p in polys:
            if p[:, 1].min() < k - 1e-6 and p[:, 1].max() > k + 1e-6: nxt += [np.array(q) for q in split_s(p, k)]
            else: nxt.append(p)
        polys = nxt
    return polys
def emit3(P3, pc, zn, want):
    P3 = [p for i, p in enumerate(P3) if np.linalg.norm(p - P3[i - 1]) > 1e-6]
    if len(P3) < 3: return
    P3 = np.array(P3); v = nrm(P3)
    if np.linalg.norm(v) < 1e-9: return
    if v @ want < 0: P3 = P3[::-1]; v = -v
    u = v / np.linalg.norm(v); c = P3.mean(0)
    if len(P3) == 3 or np.abs((P3 - c) @ u).max() < 2e-3: F_.append((P3, pc, zn))
    else:
        for i in range(1, len(P3) - 1): emit3([P3[0], P3[i], P3[i + 1]], pc, zn, want)
def emitp(poly, pc, zn, dp=None, centre=None):
    """param polygon (x, s, h) -> 3D, cut at the kinks; facing along the param step dp, or away from the param point centre"""
    for q in kinks(poly):
        P3 = [W(*p) for p in q]; m = q.mean(0)
        want = (W(*(m + np.asarray(dp))) - W(*m)) if dp is not None else (np.mean(P3, 0) - W(*centre))
        emit3(P3, pc, zn, want)
def pbox(xr, sr, hr, pc, zn, skip=()):
    (x0, x1), (s0, s1), (h0, h1) = xr, sr, hr; c = np.array([(x0 + x1) / 2, (s0 + s1) / 2, (h0 + h1) / 2])
    Fs = {'x0': [(x0, s0, h0), (x0, s1, h0), (x0, s1, h1), (x0, s0, h1)], 'x1': [(x1, s0, h0), (x1, s1, h0), (x1, s1, h1), (x1, s0, h1)],
          's0': [(x0, s0, h0), (x1, s0, h0), (x1, s0, h1), (x0, s0, h1)], 's1': [(x0, s1, h0), (x1, s1, h0), (x1, s1, h1), (x0, s1, h1)],
          'h0': [(x0, s0, h0), (x1, s0, h0), (x1, s1, h0), (x0, s1, h0)], 'h1': [(x0, s0, h1), (x1, s0, h1), (x1, s1, h1), (x0, s1, h1)]}
    for k, q in Fs.items():
        if k not in skip: emitp(q, pc, zn, centre=c)
def pcyl(xc, sc, r, h0, h1, pc, zn, k=8):
    """short cylinder standing out of the wall (h0 on the surface, h1 < h0 into the room); base not emitted"""
    ring = [(xc + r * math.cos(2 * math.pi * i / k), sc + r * math.sin(2 * math.pi * i / k)) for i in range(k)]
    for i in range(k):
        a, b = ring[i], ring[(i + 1) % k]; emitp([(*a, h0), (*b, h0), (*b, h1), (*a, h1)], pc, zn, centre=(xc, sc, (h0 + h1) / 2))
    emitp([(*p, h1) for p in ring], pc, zn, dp=(0, 0, -1.0))
# ---- the curve 0.25 inside the reveal (both versions return along it) --------------------------------------------------------------------------------------------------------
DEL, HEND, SEAL, LT, HW = 0.1, 6.6, 6.95, 0.05, -0.02          # return inset, return end, seal tip, return sheet thickness, wall hairline (no contact with the liner)
X0, X1, SLO, SHI = XA + DEL, XF - DEL, S_SILL + DEL, S_HEAD - DEL
def curve(R, kc=8):
    """closed rounded rectangle in (x, s), corner radius R: list of (x, s, nx, ns, tag) with kink breakpoints on the jambs; tag = edge name"""
    out = []
    def arc(cx, cs, a0, a1, tag):
        for j in range(kc + 1): a = math.radians(a0 + (a1 - a0) * j / kc); out.append((cx + R * math.cos(a), cs + R * math.sin(a), math.cos(a), math.sin(a), tag))
    def line(p0, p1, nn, tag, brk=()):
        brk = sorted(float(b) for b in brk if min(p0[1], p1[1]) + 1e-6 < b < max(p0[1], p1[1]) - 1e-6)
        ss = [p0, *[(p0[0], b) for b in (brk if p1[1] > p0[1] else brk[::-1])], p1]
        for p in ss: out.append((p[0], p[1], nn[0], nn[1], tag))
    if R > 0:
        line((X0 + R, SLO), (X1 - R, SLO), (0, -1), 'sill'); arc(X1 - R, SLO + R, -90, 0, 'c_sf')
        line((X1, SLO + R), (X1, SHI - R), (1, 0), 'jamb_fore', KINK[1:3]); arc(X1 - R, SHI - R, 0, 90, 'c_hf')
        line((X1 - R, SHI), (X0 + R, SHI), (0, 1), 'head'); arc(X0 + R, SHI - R, 90, 180, 'c_ha')
        line((X0, SHI - R), (X0, SLO + R), (-1, 0), 'jamb_aft', KINK[1:3]); arc(X0 + R, SLO + R, 180, 270, 'c_sa')
    pts_ = []
    for p in out:
        if not pts_ or np.hypot(p[0] - pts_[-1][0], p[1] - pts_[-1][1]) > 1e-6: pts_.append(p)
    if np.hypot(pts_[0][0] - pts_[-1][0], pts_[0][1] - pts_[-1][1]) < 1e-6: pts_.pop()
    return pts_
# ---- the console fore strut where it meets the wall: slot range in s (strut points with -1.0 <= h <= 0 on facet 1) -------------------------------------------------------------
def to_param(y, z):
    t = (LV[1] - LV[0]) / SK[1]; d = DV[0] / 7.0; A = np.array([[t[0], d[0]], [t[1], d[1]]]); s, h = np.linalg.solve(A, np.array([y, z]) - LV[0]); return s, h
ST = [f for f in np.flatnonzero(piece == 'duty_end_strut')]; SPTS = []
for f in ST:
    P = pts[off[f]:off[f + 1]]
    for i in range(1, len(P) - 1):
        for a in np.linspace(0, 1, 41):
            for b in np.linspace(0, 1 - a, max(2, int(41 * (1 - a)))):
                q = P[0] + a * (P[i] - P[0]) + b * (P[i + 1] - P[0]); s, h = to_param(q[1], q[2])
                if -1.45 <= h <= 0.3: SPTS.append(s)
STRUT_X = (595.6, 596.8); SLOT_S = (round(min(SPTS) - 0.6, 2), round(max(SPTS) + 0.6, 2)); SLOT_X = (595.2, 597.2)
assert SLOT_S[1] < S_SILL - 1.0, SLOT_S
LAY = {'wall': {'sKinks': SK.round(3).tolist(), 'opening': {'x': [XA, XF], 's': [round(S_SILL, 3), round(S_HEAD, 3)], 'z': [34.27, 183.0]}, 'depthLinerToGlass': 7.0,
                'returnInsetCm': DEL, 'returnEndsBeforeGlassCm': round(7.0 - HEND, 2)}, 'strut': {'x': list(STRUT_X), 'wallSlotS': list(SLOT_S)}}
def save(tag, info):
    os.makedirs(os.path.join(OUT, tag, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, tag, 'data', 'pieces.npz'), n=np.r_[n_, [len(f[0]) for f in F_]], pts=np.concatenate([pts] + [f[0] for f in F_]),
                        part=np.r_[part, [IC] * len(F_)], piece=np.r_[piece, [f[1] for f in F_]], zone=np.r_[zone, [f[2] for f in F_]], isNew=np.r_[np.zeros(len(n_), bool), np.ones(len(F_), bool)])
    V = np.concatenate([f[0] for f in F_])
    LAY[tag] = dict(info, newFaces=len(F_), newTriangles=int(sum(len(f[0]) - 2 for f in F_)), bounds={'min': V.min(0).round(2).tolist(), 'max': V.max(0).round(2).tolist()},
                    pieces={p: int(c) for p, c in zip(*np.unique([f[1] for f in F_], return_counts=True))})
    print(tag, LAY[tag]['newFaces'], LAY[tag]['newTriangles'], LAY[tag]['bounds'], LAY[tag]['pieces'], flush=True)
# ================================================================ A  continuous folded sheet ===========================================================================
def version_A():
    F_.clear(); P = 'ow_a_sheet_rnd'; Z = 'liner'; R, RF, PR = 1.5, 1.0, 1.0           # opening corner radius (kept small: seated sight and clear opening), fold radius, stand-off (= fold radius)
    PX0, PX1, PS0, PS1 = 430.0, 610.0, 0.4, S_HEAD + 10.0                               # sheet outline: 10 cm flanges, down to 0.4 above the floor line
    C = curve(R); n = len(C)
    prof = [(RF - RF * math.sin(math.radians(90 * j / 4)), -RF * math.cos(math.radians(90 * j / 4))) for j in range(5)] + [(0.0, HEND)]
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]
        for k in range(len(prof) - 1):
            (ua, ha), (ub, hb) = prof[k], prof[k + 1]
            q = [(a[0] + ua * a[2], a[1] + ua * a[3], ha), (b[0] + ua * b[2], b[1] + ua * b[3], ha), (b[0] + ub * b[2], b[1] + ub * b[3], hb), (a[0] + ub * a[2], a[1] + ub * a[3], hb)]
            if k < 4:   # fold: away from the fold axis (u = RF, h = 0)
                ctr = np.array([(a[0] + b[0]) / 2 + RF * (a[2] + b[2]) / 2, (a[1] + b[1]) / 2 + RF * (a[3] + b[3]) / 2, 0.0])
                P3 = [W(*p) for p in q]; emit3(P3, P, Z, np.mean(P3, 0) - W(*ctr))
            else:       # return: faces into the opening
                m = np.mean(q, 0); emit3([W(*p) for p in q], P, Z, W(m[0] - a[2], m[1] - a[3], m[2]) - W(*m))
        # end of the sheet 0.4 before the glass
        q = [(a[0], a[1], HEND), (b[0], b[1], HEND), (b[0] + LT * b[2], b[1] + LT * b[3], HEND), (a[0] + LT * a[2], a[1] + LT * a[3], HEND)]
        emit3([W(*p) for p in q], P, Z, W(a[0], a[1], HEND + 1) - W(a[0], a[1], HEND))
    # flat sheet at h = -PR: outline minus the rounded hole (radius R + RF about the same centres) minus the strut slot
    hx0, hx1, hs0, hs1, RH = X0 - RF, X1 + RF, SLO - RF, SHI + RF, R + RF
    h = -PR; up = (0, 0, -1.0)
    def rect(x0, x1, s0, s1): emitp([(x0, s0, h), (x1, s0, h), (x1, s1, h), (x0, s1, h)], P, Z, dp=up)
    xs = sorted([PX0, hx0, hx0 + RH, hx1 - RH, SLOT_X[0], SLOT_X[1], hx1, PX1]); assert all(np.diff(xs) > 0), xs
    for x0, x1 in zip(xs[:-1], xs[1:]):
        if (x0, x1) == SLOT_X: rect(x0, x1, PS0, SLOT_S[0]); rect(x0, x1, SLOT_S[1], hs0)
        else: rect(x0, x1, PS0, hs0)
    for x0, x1 in zip(xs[:-1], xs[1:]): rect(x0, x1, hs1, PS1)                            # over the head (x breaks kept so the fold edge has no T-joints)
    rect(PX0, hx0, hs0, hs1); rect(hx1, PX1, hs0, hs1)                                    # side flanges
    for (cx, cs, ox, os_, a0) in ((hx0 + RH, hs0 + RH, hx0, hs0, 180), (hx1 - RH, hs0 + RH, hx1, hs0, 270), (hx1 - RH, hs1 - RH, hx1, hs1, 0), (hx0 + RH, hs1 - RH, hx0, hs1, 90)):
        arc = [(cx + RH * math.cos(math.radians(a0 + 90 * j / 8)), cs + RH * math.sin(math.radians(a0 + 90 * j / 8))) for j in range(9)]
        for j in range(8): emitp([(ox, os_, h), (*arc[j], h), (*arc[j + 1], h)], P, Z, dp=up)
    # outline edges back to the wall, and the slot sides
    def edge(p0, p1, out):
        emitp([(p0[0], p0[1], h), (p1[0], p1[1], h), (p1[0], p1[1], HW), (p0[0], p0[1], HW)], P, Z, dp=(out[0], out[1], 0.0))
    edge((PX0, PS0), (PX1, PS0), (0, -1)); edge((PX1, PS0), (PX1, PS1), (1, 0)); edge((PX1, PS1), (PX0, PS1), (0, 1)); edge((PX0, PS1), (PX0, PS0), (-1, 0))
    edge((SLOT_X[0], SLOT_S[0]), (SLOT_X[1], SLOT_S[0]), (0, 1)); edge((SLOT_X[1], SLOT_S[0]), (SLOT_X[1], SLOT_S[1]), (-1, 0))
    edge((SLOT_X[1], SLOT_S[1]), (SLOT_X[0], SLOT_S[1]), (0, -1)); edge((SLOT_X[0], SLOT_S[1]), (SLOT_X[0], SLOT_S[0]), (1, 0))
    # clamp pads either side of the strut, two screws each
    for x0, x1 in ((594.0, 594.95), (597.45, 598.4)):
        pbox((x0, x1), (SLOT_S[0] - 1.0, min(SLOT_S[1] + 1.0, hs0 - 0.3)), (-PR - 0.45, -PR), 'ow_a_strut_pad', 'alloy', skip=('h1',))
        for sc in (SLOT_S[0] + 1.5, SLOT_S[1] - 1.5): pcyl((x0 + x1) / 2, sc, 0.35, -PR - 0.35, -PR - 0.7, 'ow_a_screw_rnd', 'graphite', k=6)
    return {'version': 'A continuous folded sheet', 'zone': Z, 'standOffCm': PR, 'foldRadiusCm': RF, 'openingCornerRadiusCm': R,
            'outline': {'x': [PX0, PX1], 's': [PS0, round(PS1, 3)], 'zTop': round(float(W(500, PS1, -PR)[2]), 2)}, 'slot': {'x': list(SLOT_X), 's': list(SLOT_S)},
            'mounting': 'sheet on stand-offs 1.0 off the liner; the console fore strut passes through the slot and is clamped by two pads (4 screws); to take the sheet off the console strut must be unbolted first',
            'reads': 'one light surround, no seams: the wall under the window folds into the sill return, the sill turns into the jambs through 1.5 cm radii, a thin dark seal line at the glass'}
# ================================================================ B  segmented clamp frames ============================================================================
def version_B():
    F_.clear(); BAR, ZB, FW, FH = 'ow_b_bar_rnd', 'liner_tech', 5.0, -1.2
    BLK, ZK, BOLT, ZBOLT, SEAL_P = 'ow_b_corner', 'graphite', 'ow_b_screw_rnd', 'alloy', 'ow_b_seal'
    G = 0.2                                                                   # half joint gap between segments (and between segment and corner block)
    nseg = lambda a, b: max(2, int(math.ceil((b - a - 8) / 22.0)) + 1)
    segs = []
    # sill (u outward = -s): two segments, the second stops 0.8 short of the strut
    for xa, xb in ((X0 + G, 520.0 - G), (520.0 + G, STRUT_X[0] - 0.8)): segs.append(('sill', xa, xb))
    for xa, xb in ((X0 + G, 520.0 - G), (520.0 + G, X1 - G)): segs.append(('head', xa, xb))
    jb = [(SLO + G, KINK[1] - G), (KINK[1] + G, KINK[2] - G), (KINK[2] + G, SHI - G)]
    for sa, sb in jb: segs.append(('jamb_aft', sa, sb)); segs.append(('jamb_fore', sa, sb))
    bolts = []
    for kind, a, b in segs:
        if kind == 'sill':
            pbox((a, b), (SLO - FW, SLO), (FH, HW), BAR, ZB, skip=('h1',)); pbox((a, b), (SLO - LT, SLO), (HW, HEND), BAR, ZB, skip=('h0', 's0', 'h1'))
            pbox((a, b), (SLO - LT, SLO), (HEND, SEAL), SEAL_P, 'gasket', skip=('h0', 's0')); line = [(x, SLO - FW / 2) for x in np.linspace(a + 4, b - 4, nseg(a, b))]
        elif kind == 'head':
            pbox((a, b), (SHI, SHI + FW), (FH, HW), BAR, ZB, skip=('h1',)); pbox((a, b), (SHI, SHI + LT), (HW, HEND), BAR, ZB, skip=('h0', 's1', 'h1'))
            pbox((a, b), (SHI, SHI + LT), (HEND, SEAL), SEAL_P, 'gasket', skip=('h0', 's1')); line = [(x, SHI + FW / 2) for x in np.linspace(a + 4, b - 4, nseg(a, b))]
        else:
            fore = kind == 'jamb_fore'; xf = (X1, X1 + FW) if fore else (X0 - FW, X0); xl = (X1, X1 + LT) if fore else (X0 - LT, X0); back = 'x1' if fore else 'x0'
            pbox(xf, (a, b), (FH, HW), BAR, ZB, skip=('h1',)); pbox(xl, (a, b), (HW, HEND), BAR, ZB, skip=('h0', back, 'h1'))
            pbox(xl, (a, b), (HEND, SEAL), SEAL_P, 'gasket', skip=('h0', back))
            xc = X1 + FW / 2 if fore else X0 - FW / 2; line = [(xc, s) for s in np.linspace(a + 4, b - 4, nseg(a, b))]
        bolts += line
    for p in bolts: assert all(abs(p[1] - k) > 0.8 for k in KINK), p
    for p in bolts: pcyl(p[0], p[1], 0.65, FH + 0.1, FH - 0.35, BOLT, ZBOLT)            # heads let 0.1 into the bar face
    # corner blocks (graphite, 1.8 proud, one bolt each); the fore sill block starts 0.8 past the strut and carries the last bit of sill return
    CB = [((X0 - FW - 0.2, X0), (SLO - FW - 0.2, SLO)), ((STRUT_X[1] + 0.8, X1 + FW + 0.2), (SLO - FW - 0.2, SLO)), ((X0 - FW - 0.2, X0), (SHI, SHI + FW + 0.2)), ((X1, X1 + FW + 0.2), (SHI, SHI + FW + 0.2))]
    for xr, sr in CB:
        pbox(xr, sr, (-1.8, HW), BLK, ZK, skip=('h1',)); pcyl((xr[0] + xr[1]) / 2 if xr[1] - xr[0] < 6 else xr[1] - 2.7, (sr[0] + sr[1]) / 2, 0.8, -1.7, -2.15, BOLT, ZBOLT)
    pbox((STRUT_X[1] + 0.8, X1), (SLO - LT, SLO), (HW, HEND), BLK, ZK, skip=('h0', 's0', 'h1')); pbox((STRUT_X[1] + 0.8, X1), (SLO - LT, SLO), (HEND, SEAL), SEAL_P, 'gasket', skip=('h0', 's0'))
    # cover panel under the window (between the console's feet), 0.8 proud, four quarter-turn fasteners
    PS = (float(np.interp(2.5, LV[:2, 1], SK[:2])), SLO - FW - 0.2 - 0.6); PXr = (444.0, 592.0)
    pbox(PXr, PS, (-0.8, HW), 'ow_b_panel', 'liner', skip=('h1',))
    for xq in (PXr[0] + 5.0, PXr[1] - 5.0):
        for sq in (PS[0] + 5.0, PS[1] - 5.0): pcyl(xq, sq, 1.0, -0.7, -1.05, 'ow_b_qturn_rnd', 'alloy', k=10)
    return {'version': 'B segmented clamp frames', 'zone': ZB, 'barFaceCm': FW, 'barProudCm': -FH, 'segments': {k: sum(1 for s in segs if s[0] == k) for k in ('sill', 'head', 'jamb_aft', 'jamb_fore')},
            'jointGapCm': 2 * G, 'screws': len(bolts) + 4, 'cornerBlocks': 4, 'sillStopsAtStrut': [round(STRUT_X[0] - 0.8, 2), round(STRUT_X[1] + 0.8, 2)], 'coverPanel': {'x': list(PXr), 's': [round(PS[0], 2), round(PS[1], 2)], 'fasteners': 4},
            'mounting': 'each segment screwed through its face into the wall frame; the leg runs to the glass and its gasket tip holds the pane; sill segments come out upwards through the 20 cm seam behind the console top without moving the console; the console strut lands between sill segment and corner block',
            'reads': 'darker framed opening with visible segment joints, screws and graphite corner blocks; separate cover panel under the window'}
for tag, fn in (('OWA', version_A), ('OWB', version_B)): save(tag, fn())
LAY['notes'] = {'base': 'candidate-duty-seat-b data/pieces.npz (Interior_Crew 117e231e; Interior_Sample ce54238f)', 'unchanged': 'every existing face (Hull_Crew reveal, liner, glass, console, seat)',
                'clearOpening': 'both linings return 0.1 inside the reveal; A also rounds the four corners (R 1.5)'}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('OW_LAYOUT ok', LAY['strut'])
