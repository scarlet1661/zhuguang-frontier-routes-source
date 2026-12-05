# TL26 drive radiator study (Claude): the two side radiators of SM_TL26_Hull_Crew as one piece of equipment each (panel, edge, struts, hull feet), two preview versions
# over the candidate-probe-latch-b assembly (read only). Both keep the current outline (x -940..-330, z 23..147, panel plane 14 cm off the drive-section hull line),
# the three support stations (x -900 / -640 / -370, z 45 / 125 = the current feet) and the colours (panel graphite, structure alloy).
#   A  thin-wall pressed panel: one sheet 2.4 thick with its full face; a header tube r 6.5 along the root (bottom) edge, fed by two pipes with bellows collars
#      from the hull at the middle station through a feed block on the panel back; three flow loops pressed 2.5 cm proud of the outboard face (two vertical
#      channels each, joined at the top), branching off the header; continuous folded returns (8 cm) along both ends; five plain struts
#      with saddle pads on the panel back and 18 x 18 feet on the hull.
#   B  replaceable fins: seven fins 70 wide / 2.4 thick with 20 cm air gaps, plugged through one load-bearing spine beam (16 x 10.4 section at mid height,
#      1 cm proud outboard, 7 cm into the gap) with clamp collars at every fin; the spine is the manifold: two feed pipes with bellows from the hull at the
#      middle station into its back; at each station a root block and two legs (6 x 6) from the spine back down / up to the current feet.
# Drops radiator_<side>, radiator_rib_<side>, radiator_strut_<side>, radiator_foot_<side> (292 faces). New pieces rad_a_* / rad_b_* with _port / _starboard.
# Writes <work>/data/pieces_now.npz (base, isNew cleared), pieces_A.npz, pieces_B.npz, layout.json.
# Usage: python -B rd_layout.py <candidate-probe-latch-b data/pieces.npz> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool); np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str)
HC = 'SM_TL26_Hull_Crew'; YC, ZC = -270.0, 85.0
OLD = tuple('radiator_%s%s' % (p, s) for p in ('', 'rib_', 'strut_', 'foot_') for s in ('port', 'starboard'))
X0, X1, Z0, Z1 = -940.0, -330.0, 23.0, 147.0                                    # current panel outline (both sides)
YIN0, YIN1 = -458.8, -487.8                                                     # port panel inner face at x -940 / -330 (14 cm off the hull line); outer face 2.4 further out
T = 2.4                                                                         # sheet / fin thickness (current slab)
STATIONS = (-900.0, -640.0, -370.0); ROWS = (45.0, 125.0)                        # current feet
UD = np.array([X1 - X0, YIN1 - YIN0, 0.0]); UD /= np.linalg.norm(UD); ND = np.array([UD[1], -UD[0], 0.0])   # along the panel line; outboard normal (-y side) for port
assert ND[1] < 0
def W(u, v, w):
    """port panel frame -> ship: u along x from the aft end (x = -940 + u), v = z, w outboard off the inner face"""
    return np.array([X0 + u, YIN0 + (YIN1 - YIN0) * u / (X1 - X0), v]) + w * ND
# ------------------------------------------------------------------ hull (port side) by rays from the crew hull axis
hull_idx = np.flatnonzero((part0 == HC) & (piece0 == 'shell'))
HT = np.concatenate([[[S0['pts'][off0[f]:off0[f + 1]][0], S0['pts'][off0[f]:off0[f + 1]][i], S0['pts'][off0[f]:off0[f + 1]][i + 1]] for i in range(1, n0[f] - 1)] for f in hull_idx]).astype(float)
HTX = HT[:, :, 0]; HTm = (HTX.max(1) > -1000) & (HTX.min(1) < -250) & (HT[:, :, 1].min(1) < YC)      # port, drive section (the shell facets span x -1040..-760 etc.)
HTp = HT[HTm]
def hull_hit(x, z):
    """first hull point and facet normal on a ray from the axis point (x, YC, ZC) through (x, ?, z) outboard (port)"""
    o = np.array([x, YC, ZC]); best = None
    for dy in (-1.0,):
        d = np.array([0.0, dy * math.sqrt(max(1e-6, 1 - ((z - ZC) / 175.0) ** 2)), (z - ZC) / 175.0]); d /= np.linalg.norm(d)
        t, k = B.ray_first(o, d, HTp)
        if t is not None: best = (o + d * t, HTp[k])
    assert best is not None, (x, z)
    p, tri = best; nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0]); nrm /= np.linalg.norm(nrm)
    if nrm @ (p - o) < 0: nrm = -nrm
    return p, nrm
def foot_plane(x, z, half=9.0):
    """plane of an 18 x 18 pad: mean of the hits at the centre and the four corners (the hull is a facetted cylinder)"""
    P, N = [], []
    for dx, dz in ((0, 0), (-half, -half), (half, -half), (half, half), (-half, half)):
        p, nrm = hull_hit(x + dx, z + dz); P.append(p); N.append(nrm)
    nrm = np.mean(N, 0); nrm /= np.linalg.norm(nrm); c = np.mean(P, 0); dev = max(abs((p - c) @ nrm) for p in P)
    return c, nrm, dev
# ------------------------------------------------------------------ solid helpers
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
def orient(F):
    vol = 0.0
    for V in F:
        for i in range(1, len(V) - 1): vol += np.dot(V[0], np.cross(V[i], V[i + 1])) / 6.0
    return [V[::-1].copy() for V in F] if vol < 0 else F
def hexa(P8):
    """8 corners ordered (u0v0w0, u1v0w0, u1v1w0, u0v1w0, u0v0w1, u1v0w1, u1v1w1, u0v1w1) -> 6 outward quads"""
    P8 = [np.asarray(p, float) for p in P8]; F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return orient([np.array([P8[i] for i in q]) for q in F])
def pbox(u0, u1, v0, v1, w0, w1, uu=None, ww=None):
    """parallelepiped in the panel frame (u along x, v = z, w outboard); optional trapezoid: top (w1) u range uu, top w range unchanged"""
    ua = (u0, u1) if uu is None else uu
    return hexa([W(u0, v0, w0), W(u1, v0, w0), W(u1, v1, w0), W(u0, v1, w0), W(ua[0], v0, w1), W(ua[1], v0, w1), W(ua[1], v1, w1), W(ua[0], v1, w1)])
def pboss_v(uc, v0, v1, w0, w1, base=34.0, top=26.0):
    """pressed vertical channel: trapezoid section (base wide at w0, top narrower at w1) running along v"""
    return pbox(uc - base / 2, uc + base / 2, v0, v1, w0, w1, uu=(uc - top / 2, uc + top / 2))
def pboss_h(u0, u1, vc, w0, w1, base=10.0, top=6.0):
    """pressed horizontal channel joining two vertical ones: trapezoid section along u"""
    return hexa([W(u0, vc - base / 2, w0), W(u1, vc - base / 2, w0), W(u1, vc + base / 2, w0), W(u0, vc + base / 2, w0), W(u0, vc - top / 2, w1), W(u1, vc - top / 2, w1), W(u1, vc + top / 2, w1), W(u0, vc + top / 2, w1)])
def cyl(c0, c1, r, nseg, phase=0.0):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    F = [np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)]
    return orient(F)
def bar(p0, p1, h, up=(0, 0, 1.0)):
    """square bar of half size h from p0 to p1, one side pair parallel to `up` x axis"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); ax = (p1 - p0) / np.linalg.norm(p1 - p0); a = np.cross(ax, up)
    if np.linalg.norm(a) < 1e-6: a = np.cross(ax, [1.0, 0, 0])
    a /= np.linalg.norm(a); b = np.cross(ax, a); C = [(-h, -h), (h, -h), (h, h), (-h, h)]
    P8 = [p0 + s * a + t * b for s, t in C] + [p1 + s * a + t * b for s, t in C]
    return hexa(P8)
def fbox(c, axes, lo, hi):
    """box in a frame: centre c, axes (3 unit vectors), extents lo..hi along them"""
    a0, a1, a2 = [np.asarray(a, float) for a in axes]; lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    P8 = [np.asarray(c, float) + a0 * x + a1 * y + a2 * z for z in (lo[2], hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
    return hexa(P8)
def mirror(F):
    return [np.c_[V[:, 0], -540.0 - V[:, 1], V[:, 2]][::-1].copy() for V in F]
# ------------------------------------------------------------------ feet (shared by A and B): the current foot positions on the real hull facets
FEET = {}
for xs in STATIONS:
    for zs in ROWS:
        c, nrm, dev = foot_plane(xs, zs); t = np.cross([1.0, 0, 0], nrm); t /= np.linalg.norm(t); FEET[(xs, zs)] = (c, nrm, t, dev)
# ------------------------------------------------------------------ build
def build(tag):
    keep = ~((part0 == HC) & np.isin(piece0, OLD)); idx = np.flatnonzero(keep); n = n0[idx]; pts = np.concatenate([S0['pts'][off0[i]:off0[i + 1]] for i in idx]); part, piece, zone = part0[idx].copy(), piece0[idx].copy(), zone0[idx].copy()
    NEW = []; PORT = []
    def emit(pc, F, zn): PORT.extend((pc, np.asarray(V, float), zn) for V in F)
    pre = 'rad_%s_' % tag.lower()
    for (xs, zs), (c, nrm, t, dev) in FEET.items():
        emit(pre + 'foot', fbox(c, ([1.0, 0, 0], t, nrm), (-9.0, -9.0, -1.2), (9.0, 9.0, 1.6)), 'alloy')          # 18 x 18 pad let 1.2 into the facetted skin, 1.6 proud
    L = X1 - X0
    if tag == 'A':
        emit(pre + 'sheet', pbox(0.5, L - 0.5, Z0 + 0.1, Z1 - 0.1, 0.1, T - 0.1), 'graphite')                      # the sheet: ends 0.5 inside the fold pieces, faces 0.1 inside the fold faces (one solid, no shared planes)
        for u0, u1 in ((0.0, T), (L - T, L)): emit(pre + 'fold_end', pbox(u0, u1, Z0, Z1, -8.0, T), 'graphite')  # continuous returns 8 cm towards the hull at both ends (the top edge stays open so the gap reads)
        HV, HW, HR = Z0 + 7.0, -2.0, 6.5                                                                         # header: axis 7 above the bottom edge, 2 cm inside the sheet plane (8.5 into the gap, 2.1 proud)
        emit(pre + 'header', cyl(W(10.0, HV, HW), W(L - 10.0, HV, HW), HR, 16, math.pi / 16), 'alloy')
        for k in range(3):                                                                                       # three pressed loops: two vertical channels off the header, joined at the top
            uc = 105.0 + 200.0 * k; ua, ub = uc - 50.0, uc + 50.0
            for u in (ua, ub): emit(pre + 'channel', pboss_v(u, HV, Z1 - 19.0, T - 0.3, T + 2.5), 'graphite')
            emit(pre + 'channel', pboss_h(ua - 16.8, ub + 16.8, Z1 - 24.0, T - 0.4, T + 2.4), 'graphite')
        for (xs, zs), (c, nrm, t, dev) in FEET.items():
            u = xs - X0
            if xs == STATIONS[1] and zs == ROWS[0]: continue                                                     # the middle lower station is the feed
            emit(pre + 'pad', pbox(u - 7.0, u + 7.0, zs - 7.0, zs + 7.0, -1.8, 0.3), 'alloy')                   # saddle pad on the panel back, 0.3 into the sheet
            root = c - nrm * 1.0; tip = W(u, zs, -1.2); tip = np.array([xs, tip[1], zs])                         # strut along y from 1.0 inside the hull to 0.6 inside the pad
            emit(pre + 'strut', fbox((root + tip) / 2, ([1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]), (-3.0, -abs(tip[1] - root[1]) / 2, -3.0), (3.0, abs(tip[1] - root[1]) / 2, 3.0)), 'alloy')
        xs, zs = STATIONS[1], ROWS[0]; u = xs - X0; c, nrm, t, dev = FEET[(xs, zs)]
        emit(pre + 'feed_block', pbox(u - 12.0, u + 12.0, HV + 4.0, zs + 8.0, -8.3, 0.3), 'alloy')              # feed block on the panel back, over the header
        for dx in (-9.0, 9.0):
            p0 = c + np.array([dx, 0, 0]) - nrm * 1.0; q = W(u + dx, zs, -8.3 + 1.0); p1 = np.array([xs + dx, q[1], zs])
            emit(pre + 'pipe', cyl(p0, p1, 3.5, 12), 'alloy'); emit(pre + 'bellows', cyl(c + np.array([dx, 0, 0]) + nrm * 0.6, c + np.array([dx, 0, 0]) + nrm * 5.6, 5.0, 12, math.pi / 12), 'gasket')
    else:
        NF, FW, GAP = 7, 70.0, 20.0; SV0, SV1, SW0, SW1 = ZC - 8.0, ZC + 8.0, -7.0, T + 1.0                       # fins; spine section
        for k in range(NF):
            u0 = k * (FW + GAP); emit(pre + 'fin', pbox(u0, u0 + FW, Z0, Z1, 0.0, T), 'graphite')
            for v0, v1 in ((SV0 - 6.0, SV0 + 0.1), (SV1 - 0.1, SV1 + 6.0)):                                      # clamp collars round the fin root above and below the spine
                emit(pre + 'collar', pbox(max(u0 - 1.5, 0.3), min(u0 + FW + 1.5, L - 0.3), v0, v1, -0.9, T + 0.9), 'alloy')   # kept inside the current outline at the two ends (0.2 inside the spine end faces)
        emit(pre + 'spine', pbox(0.1, L - 0.1, SV0, SV1, SW0, SW1), 'alloy')
        for xs in STATIONS:
            u = xs - X0; emit(pre + 'root', pbox(u - 6.0, u + 6.0, ZC - 6.0, ZC + 6.0, -9.5, SW0 + 1.0), 'alloy')   # root block on the spine back
            for zs in ROWS:
                c, nrm, t, dev = FEET[(xs, zs)]; p0 = W(u, ZC + (2.0 if zs > ZC else -2.0), -8.5); p1 = c + nrm * 0.4
                emit(pre + 'leg', bar(p0, p1, 3.0), 'alloy')
        xs = STATIONS[1]; u = xs - X0; c, nrm, dev = hull_hit(xs, ZC)[0], hull_hit(xs, ZC)[1], 0.0
        for dx in (-10.0, 10.0):
            p0 = c + np.array([dx, 0, 0]) - nrm * 1.0; q = W(u + dx, ZC, SW0 + 1.0); p1 = np.array([xs + dx, q[1], ZC])
            emit(pre + 'pipe', cyl(p0, p1, 3.5, 12), 'alloy'); emit(pre + 'bellows', cyl(c + np.array([dx, 0, 0]) + nrm * 0.6, c + np.array([dx, 0, 0]) + nrm * 5.6, 5.0, 12, math.pi / 12), 'gasket')
    for pc, V, zn in PORT: NEW.append((pc + '_port', V, zn))
    for pc, V, zn in PORT: NEW.append((pc + '_starboard', mirror([V])[0], zn))
    NN = len(NEW)
    out = {'n': np.r_[n, [len(V) for _, V, _ in NEW]].astype(n0.dtype), 'pts': np.concatenate([pts] + [V for _, V, _ in NEW]), 'part': np.r_[part, [HC] * NN], 'piece': np.r_[piece, [pc for pc, _, _ in NEW]],
           'zone': np.r_[zone, [zn for _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    cnt = {}
    for pc, V, zn in NEW: cnt.setdefault(pc, [0, 0, zn]); cnt[pc][0] += 1; cnt[pc][1] += len(V) - 2
    return {'droppedFaces': int((~keep).sum()), 'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, V, _ in NEW)), 'pieces': cnt}
REP = {t: build(t) for t in ('A', 'B')}
LAY = {'base': BASE, 'outline': {'x': [X0, X1], 'z': [Z0, Z1], 'portInnerFaceY': [YIN0, YIN1], 'thickness': T, 'offHullLineCm': 14.0, 'starboard': 'mirror about y -270'},
       'stations': {'x': list(STATIONS), 'z': list(ROWS), 'feet': {'%d/%d' % (xs, zs): {'centre': [round(float(v), 2) for v in c], 'normal': [round(float(v), 4) for v in nrm], 'facetDeviationCm': round(float(dev), 3)} for (xs, zs), (c, nrm, t, dev) in FEET.items()}},
       'A': {'sheet': 'u 0.5..609.5, z 23.1..146.9, w 0.1..2.3 inside the two fold pieces (graphite)', 'folds': 'both ends 2.4 thick, 8 cm return towards the hull (u 0..2.4 and 607.6..610); the top edge is left open so the gap reads from above', 'header': 'r 6.5, 16-gon, axis z 30 / w -2 (8.5 cm into the gap, 2.1 proud), u 10..600 (alloy)',
             'loops': 'three; vertical channels at u 55/155, 255/355, 455/555 (base 34, top 26, 2.5 proud, from the header to z 128) joined by a top channel at z 123 (base 10, top 6, 2.4 proud)',
             'feed': 'middle lower station: two pipes r 3.5 at x -649 / -631 from the hull (bellows collars r 5, gasket) into a 24 x 19 x 8.6 block on the panel back over the header',
             'struts': 'five 6 x 6 struts along y from 1.0 inside the hull to 0.6 inside a 14 x 14 pad (1.8 thick, 0.3 into the sheet); 18 x 18 feet let 1.2 into the facetted skin'},
       'B': {'fins': 'seven 70 x 124 x 2.4 (graphite) with 20 cm gaps, u 0..610', 'spine': 'u 0.1..609.9, z 77..93, w -7..3.4 (alloy); the fins pass through it', 'collars': '6 cm bands above and below the spine round every fin, 0.9 proud both faces (alloy)',
             'legs': 'per station a 12 x 12 root block on the spine back (w -9.5..-6) and two 6 x 6 legs to the feet at z 45 / 125', 'feed': 'two pipes r 3.5 at x -650 / -630, z 85 from the hull (bellows) into the spine back'},
       'dropped': {'faces': REP['A']['droppedFaces'], 'pieces': list(OLD)}, 'counts': REP}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('RD_LAYOUT', json.dumps({t: {k: v for k, v in REP[t].items() if k != 'pieces'} for t in REP}), 'feet dev', {('%d/%d' % k): round(float(v[3]), 2) for k, v in FEET.items()})
