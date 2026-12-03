# TL26 duty watch seat study (Claude): A / B versions of the second crew member's fixed seat at the duty console, over the current cumulative ship
# (candidate-duty-console-b pieces: Interior_Crew d05a4562, Interior_Sample ce54238f). Only Interior_Crew changes.
#
# Now: duty_seat = a closed 'seat' box x 496..544, y -230..-182, z -0.6..46 and duty_seat_back = a slab y -238..-230.5, z 46.5..104 standing on nothing. The operator sits at
#   x 520 facing +y (the window and the duty console B); seated eye (520, -206, 118). The walk R1_analyst / R3_rest_to_watch ends behind the seat at (520, -278).
# Both versions stay inside the old envelope (x 496..544, y -238..-182) so the seated eye, the knee box (x 498..542, y -182..-140, z 46..64) and the R1 / R3 margins hold;
#   seat cushion top 46.0 at the front edge, about 45 at the back as now.
#   A  thin-shell fixed work seat: one 1.2 cm moulded sheet (bulkhead grey). Side section = a shallow U: its side rims run continuously from the pan up the back, where
#      they rise into 6 cm wings and fade into a rolled top lip; at the front the pan rolls down over the knees' edge. A thin cushion lies inside the pan between the rims.
#      Support: a tilted mounting plate under the pan, a collar and a round column r 4 down to a cast floor base (flange r 15 + cone) bolted to the deck by 6 bolts.
#   B  bent-tube work seat: two alloy side frames, each one tube r 1.6 that runs from the top of the back down behind the back pad, bends forward under the seat as a rail
#      and bends down into the front leg; a straight rear leg welded under the bend; two cross tubes. The rails carry a separate seat cushion on a graphite board (clips),
#      the posts carry a separate back cushion on its own board (clamps); every leg ends in a socket on a bolted foot plate.
# Usage: python -B ws_layout.py <base pieces.npz> <out dir>  -> <out>/<tag>/data/pieces.npz for tags WSA WSB, <out>/layout.json
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3_kit as G
import ms_kit as M
NPZ, OUT = sys.argv[1:3]; D = dict(np.load(NPZ)); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); n_ = D['n']; pts = D['pts']
IC = 'SM_TL26_Interior_Crew'; P = 'duty_seat'
DROP = ['duty_seat', 'duty_seat_back']
DM = (part == IC) & np.isin(piece, DROP); assert DM.sum() == 11, DM.sum()
def ccw2(Q):
    Q = [np.asarray(p, float) for p in Q]; return Q[::-1] if G.area2(Q) < 0 else Q
def circ(cx, cy): return M.rrect(cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5)
def CYL(cx, cy, r, z0, z1, pc, zn, k=4): M.ringsolid(circ(cx, cy), [0.5] * 4, [(r - 0.5, z0), (r - 0.5, z1)], pc, zn, IC, k=k)
def BOX(x0, x1, y0, y1, z0, z1, pc, zn): G.box(x0, x1, y0, y1, z0, z1, pc, zn, IC)
def TUBE(path, r, seg, pc, zn, B, caps=(True, True)): G.sweep([np.asarray(p, float) for p in path], r, seg, pc, zn, IC, B=B, caps=caps)
def fpath(Pp, Rs, ks):
    """2D / 3D polyline with corner i (1..n-2) rounded by radius Rs[i-1] in ks[i-1] steps"""
    Pp = [np.asarray(p, float) for p in Pp]; out = [Pp[0]]
    for i in range(1, len(Pp) - 1):
        a, b, c = Pp[i - 1], Pp[i], Pp[i + 1]; u = (a - b) / np.linalg.norm(a - b); v = (c - b) / np.linalg.norm(c - b); ang = math.acos(max(-1, min(1, float(u @ v))))
        R = Rs[i - 1]; k = ks[i - 1]; t = R / math.tan(ang / 2); assert t < min(np.linalg.norm(a - b), np.linalg.norm(c - b)), (i, t)
        p1, p2 = b + u * t, b + v * t; bis = (u + v) / np.linalg.norm(u + v); cc = b + bis * (R / math.sin(ang / 2))
        e1, e2 = (p1 - cc) / R, (p2 - cc) / R; th = math.acos(max(-1, min(1, float(e1 @ e2))))
        if len(b) == 2: w = np.array([-e1[1], e1[0]]); w = w if w @ e2 > 0 else -w
        else: w = np.cross(np.cross(e1, e2), e1); w /= np.linalg.norm(w)
        for j in range(k + 1): a_ = th * j / k; out.append(cc + R * (math.cos(a_) * e1 + math.sin(a_) * w))
    out.append(Pp[-1]); return out
def xf_from(i0, Mx, t): M.xform_from(i0, Mx, t)
def turn(a, b, c): return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
def inset_edges(C, ds):
    """CCW polygon C, edge i (C[i] -> C[i+1]) moved inward by ds[i] (copy of mb_layout)"""
    C = [np.asarray(c, float) for c in C]; n = len(C); L = []
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]; t = (b - a) / np.linalg.norm(b - a); L.append((a + np.array([-t[1], t[0]]) * ds[i], t))
    out = []
    for i in range(n):
        (p, u), (q, v) = L[i - 1], L[i]; s = np.linalg.solve(np.array([u, -v]).T, q - p); out.append(p + u * s[0])
    return out
def soft_prism(x0, x1, C, R, ds, re, ke, k, pc, zn, pt=IC):
    """upholstered prism along x (copy of mb_layout.soft_prism): edges with ds = 1 are rounded off at both ends by a quarter circle re; ds = 0 edges stay put"""
    C = [np.asarray(c, float) for c in C]
    if G.area2(C) < 0: raise ValueError('profile not CCW')
    n = len(C); cv = [turn(C[i - 1], C[i], C[(i + 1) % n]) > 0 for i in range(n)]; adj = [max(ds[i - 1], ds[i]) for i in range(n)]
    phis = [math.pi / 2 * j / ke for j in range(ke + 1)]
    seq = [(x0 + re * (1 - math.sin(p)), re * (1 - math.cos(p))) for p in phis[::-1]] + [(x1 - re * (1 - math.sin(p)), re * (1 - math.cos(p))) for p in phis]
    xs, prof = [], []
    for x, d in seq:
        Q = inset_edges(C, [e * d for e in ds]); Rk = [(R[i] - d * adj[i]) if cv[i] else (R[i] + d * adj[i]) for i in range(n)]
        assert all(r >= 0.1 or R[i] < 0.1 for i, r in enumerate(Rk)), (pc, Rk)
        xs.append(x); prof.append(M.fil(Q, Rk, k))
    assert len({len(p) for p in prof}) == 1, pc
    G.loft(xs, prof, pc, zn, pt, tri=True)
LAY = {}
def save(tag, info):
    keep = ~DM; os.makedirs(os.path.join(OUT, tag, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(OUT, tag, 'data', 'pieces.npz'), n=np.r_[n_[keep], [len(f[0]) for f in G.F_]], pts=np.concatenate([pts[np.repeat(keep, n_)]] + [np.asarray(f[0], float) for f in G.F_]),
                        part=np.r_[part[keep], [f[3] for f in G.F_]], piece=np.r_[piece[keep], [f[1] for f in G.F_]], zone=np.r_[zone[keep], [f[2] for f in G.F_]], isNew=np.r_[np.zeros(keep.sum(), bool), np.ones(len(G.F_), bool)])
    V = np.concatenate([np.asarray(f[0], float) for f in G.F_])
    LAY[tag] = dict(info, newFaces=len(G.F_), newTriangles=int(sum(len(f[0]) - 2 for f in G.F_)), bounds={'min': V.min(0).round(2).tolist(), 'max': V.max(0).round(2).tolist()},
                    droppedFaces=int(DM.sum()), droppedPieces=DROP, pieces=sorted(set(f[1] for f in G.F_)))
    print(tag, LAY[tag]['newFaces'], LAY[tag]['newTriangles'], LAY[tag]['bounds'], flush=True)
# ---------------------------------------------------------------- A: thin shell
TH = 1.2                                                                          # sheet thickness
SP = fpath([(-184.2, 37.4), (-184.2, 40.2), (-222.5, 38.6), (-232.0, 98.0), (-236.4, 95.0)], [2.2, 7.5, 2.4], [4, 8, 5])   # inner (seated) surface, (y, z)
def zpan(y): return 40.2 + (y + 184.2) * (1.6 / 38.3)                           # flat pan, inner surface
ALPHA = math.atan2(1.6, 38.3)
def shell_section(W, h, k=4):
    Rin = min(2.0, 0.45 * h); Rt = 0.55
    C = [(-W, -TH), (W, -TH), (W, h), (W - TH, h), (W - TH, 0.0), (-W + TH, 0.0), (-W + TH, h), (-W, h)]
    return M.fil(C, [Rin + TH, Rin + TH, Rt, Rt, Rin, Rin, Rt, Rt], k)
def shell():
    S2 = np.array(SP); seg = np.linalg.norm(np.diff(S2, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; send = s[-1]
    T = np.gradient(S2, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    rings = []; HH = []; WW = []
    for i, (y, z) in enumerate(S2):
        if z < 41.0 and y > -216.0: h = float(np.interp(y, [-216.0, -191.5, -186.6, -184.2], [3.2, 3.2, 2.2, 1.6]))
        else: h = float(np.interp(z, [38.0, 45.0, 65.0, 85.0, 95.0], [3.2, 3.4, 6.0, 6.0, 3.6]))
        h = min(h, float(np.interp(send - s[i], [0.0, 5.0], [1.6, 3.6])))
        W = float(np.interp(z, [45.0, 99.0], [23.5, 22.0])) if (z >= 41.0 or y <= -216.0) else 23.5
        Nn = np.array([0.0, T[i][1], -T[i][0]])                                   # user side = right of travel: (t_z, -t_y) in (y, z)
        C = np.array([520.0, y, z]); X = np.array([1.0, 0.0, 0.0])
        rings.append([C + u * X + nn * Nn for u, nn in shell_section(W, h)]); HH.append(h); WW.append(W)
    rings = [np.array(r) for r in rings]; n = len(rings[0]); assert all(len(r) == n for r in rings)
    sec0 = shell_section(23.5, 3.2)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]; tt = np.array([0.0, *T[i]])
        for k in range(n):
            q = np.array([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]); e = q[1] - q[0]
            # outward of edge k in the section: the section is CCW in (u, n) -> outward = edge turned clockwise; in 3D = (dn) X - (du) N (sign fixed by the quad normal test)
            nr = np.cross(q[1] - q[0], q[2] - q[0]) + np.cross(q[2] - q[0], q[3] - q[0])
            mid = q.mean(0); ctr = (A.mean(0) + B.mean(0)) / 2
            du, dn = sec0[(k + 1) % n] - sec0[k]
            Ni = np.array([0.0, T[i][1], -T[i][0]]); exp = dn * np.array([1.0, 0, 0]) - du * Ni
            if nr @ exp < 0: q = q[::-1]
            d = abs(np.dot(q[3] - q[0], np.cross(q[1] - q[0], q[2] - q[0]) / (np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) + 1e-12)))
            if d > 1e-4: G.face(q[[0, 1, 2]], P + '_shell', 'bulkhead', IC); G.face(q[[0, 2, 3]], P + '_shell', 'bulkhead', IC)
            else: G.face(q, P + '_shell', 'bulkhead', IC)
    for i, out in ((0, -1.0), (len(rings) - 1, 1.0)):
        sec = shell_section(WW[i], HH[i]); tri = G.earclip(ccw2(sec)); R3 = rings[i]
        # map the CCW 2D section to the 3D ring (same order as shell_section, which is CCW already)
        assert G.area2(sec) > 0
        tt = np.array([0.0, *T[i]]) * out
        for t3 in tri:
            q = R3[list(t3)]; nr = np.cross(q[1] - q[0], q[2] - q[0])
            G.face(q if nr @ tt > 0 else q[::-1], P + '_shell', 'bulkhead', IC)
    return {'path': [list(map(float, p)) for p in np.array(SP)[[0, -1]]], 'rimHeights': [round(min(HH), 2), round(max(HH), 2)], 'width': [round(min(WW) * 2, 2), round(max(WW) * 2, 2)], 'sections': len(rings)}
def cushion_A():
    y_r, y_f = -215.0, -186.6; zb_r, zb_f = zpan(y_r) - 0.15, zpan(y_f) - 0.15
    C = [(y_r, zb_r), (y_f, zb_f), (y_f, 46.6), (y_r, 45.1)]
    soft_prism(499.3, 540.7, C, [1.7, 1.7, 3.0, 2.6], [0, 1, 1, 1], 1.5, 3, 4, P + '_cushion_rnd', 'seat', IC)
    return {'x': [499.3, 540.7], 'y': [y_r, y_f], 'top': [45.1, 46.6], 'bottomIntoPanCm': 0.15}
def pedestal_A():
    yc = -205.0; zo = zpan(yc) - TH / math.cos(ALPHA); ztop = zo + 0.1
    Rx = np.array([[1.0, 0, 0], [0, math.cos(ALPHA), -math.sin(ALPHA)], [0, math.sin(ALPHA), math.cos(ALPHA)]])
    i0 = len(G.F_); G.box(506.0, 534.0, -11.0, 11.0, -1.0, 0.0, P + '_mount', 'alloy', IC); xf_from(i0, Rx, [0.0, yc, ztop])
    zc_bot = ztop - 1.0
    M.ringsolid(circ(520.0, yc), [0.5] * 4, [(5.1, zc_bot - 4.0), (5.1, zc_bot + 0.25)], P + '_collar_rnd', 'alloy', IC, k=5)
    M.ringsolid(circ(520.0, yc), [0.5] * 4, [(3.5, 7.4), (3.5, zc_bot - 3.6)], P + '_column_rnd', 'alloy', IC, k=5)
    M.ringsolid(circ(520.0, yc), [0.5] * 4, [(14.5, -0.3), (14.5, 1.2), (10.5, 1.2), (4.6, 8.0)], P + '_base_rnd', 'alloy', IC, k=6)
    bolts = []
    for a in range(6):
        t = math.radians(30.0 + 60.0 * a); bx, by = 520.0 + 12.8 * math.cos(t), yc + 12.8 * math.sin(t); CYL(bx, by, 0.9, 1.0, 1.9, P + '_bolt_rnd', 'gasket'); bolts.append([round(bx, 2), round(by, 2)])
    return {'mountPlate': {'x': [506.0, 534.0], 'y': [yc - 11.0, yc + 11.0], 'tiltDeg': round(math.degrees(ALPHA), 2), 'topIntoShellCm': 0.1}, 'column': {'centre': [520.0, yc], 'r': 4.0, 'z': [7.4, round(zc_bot - 3.6, 2)]},
            'collar': {'r': 5.6, 'z': [round(zc_bot - 4.0, 2), round(zc_bot + 0.25, 2)]}, 'base': {'flangeR': 15.0, 'z': [-0.3, 1.2], 'coneTop': [5.1, 8.0], 'intoDeckCm': 0.3}, 'bolts': bolts}
def version_A():
    G.F_.clear()
    sh = shell(); cu = cushion_A(); pe = pedestal_A()
    return {'version': 'A thin-shell fixed work seat', 'shell': sh, 'cushion': cu, 'pedestal': pe,
            'reads': 'from the walk: the light sheet edge (1.2 cm) runs round the pan and up the back as one rim; wings 6 cm at the shoulders; dark cushion inside the pan; one column on a round base',
            'loadPath': 'cushion -> shell pan -> mounting plate -> collar / column -> cast base -> 6 bolts into the deck'}
# ---------------------------------------------------------------- B: bent tube
RT = 1.6; XS = (500.2, 539.8)
PT_, PB_, PF_, PL_ = (-236.2, 96.5), (-229.8, 38.4), (-187.8, 38.4), (-185.6, 2.4)
RL0, RL1 = (-226.0, 38.4), (-233.6, 2.4)
DV = np.array([PT_[0] - PB_[0], PT_[1] - PB_[1]]); DV /= np.linalg.norm(DV); NV = np.array([DV[1], -DV[0]])     # post direction (up) and its normal towards the seat (+y)
assert NV[0] > 0
def post_pt(b, a): return np.array(PB_) + b * DV + a * NV                         # b along the post from the bend corner, a towards the seat
def zb(z): return (z - PB_[1]) / DV[1]                                             # b at height z (on the straight post)
def version_B():
    G.F_.clear()
    for xs in XS:
        path = fpath([(xs, *PT_), (xs, *PB_), (xs, *PF_), (xs, *PL_)], [4.0, 4.5], [6, 5])
        TUBE(path, RT, 10, P + '_frame_rnd', 'alloy', B=(1.0, 0.0, 0.0))
        TUBE([(xs, *RL0), (xs, *RL1)], RT, 10, P + '_leg_rnd', 'alloy', B=(1.0, 0.0, 0.0))
        for (fy, fz) in (PL_, RL1):
            BOX(xs - 4.2, xs + 4.2, fy - 3.2, fy + 3.2, -0.3, 0.6, P + '_foot', 'alloy')
            CYL(xs, fy, 2.5, 0.55, 3.6, P + '_socket_rnd', 'alloy')
            for dx in (-3.3, 3.3): CYL(xs + dx, fy, 0.7, 0.5, 1.2, P + '_bolt_rnd', 'gasket')
        for cy in (-199.0, -220.0): BOX(xs - 1.4, xs + 1.4, cy - 1.2, cy + 1.2, 36.3, 39.95, P + '_clip', 'graphite')
    zc = 70.0; pc = post_pt(zb(zc), 0.0)
    TUBE([(XS[0], -194.0, 38.4), (XS[1], -194.0, 38.4)], 1.2, 8, P + '_cross_rnd', 'alloy', B=(0.0, 0.0, 1.0))
    TUBE([(XS[0], pc[0], pc[1]), (XS[1], pc[0], pc[1])], 1.2, 8, P + '_cross_rnd', 'alloy', B=(0.0, 0.0, 1.0))
    # seat: board on the rails (rail top facet z 39.92), separate cushion on the board
    BOX(498.0, 542.0, -224.8, -186.5, 39.8, 40.8, P + '_board', 'graphite')
    soft_prism(497.4, 542.6, [(-225.6, 40.7), (-184.4, 40.7), (-184.4, 46.0), (-225.6, 45.0)], [1.7, 1.7, 3.0, 2.6], [0, 1, 1, 1], 1.5, 3, 4, P + '_cushion_rnd', 'seat', IC)
    # back: board on the posts (rear face 0.12 into the tubes' front facet), separate cushion
    a_tube = RT * math.cos(math.radians(18.0)); b0, b1 = zb(54.0), zb(96.0)
    BB = [post_pt(b0, a_tube - 0.12), post_pt(b0, a_tube + 0.88), post_pt(b1, a_tube + 0.88), post_pt(b1, a_tube - 0.12)]
    G.prism(498.5, 541.5, ccw2([tuple(p) for p in BB]), P + '_back_board', 'graphite', IC)
    cb0, cb1 = zb(52.0), zb(99.5); ar, af = a_tube + 0.78, a_tube + 0.78 + 4.8
    CB = [post_pt(cb0, ar), post_pt(cb0, af), post_pt(cb1, af), post_pt(cb1, ar)]
    soft_prism(497.4, 542.6, ccw2([tuple(p) for p in CB]), [1.7, 2.4, 2.4, 1.7], [1, 1, 1, 0], 1.5, 3, 4, P + '_back_pad_rnd', 'seat', IC)
    # clamps of the back board on the posts
    Mx = np.array([[1.0, 0.0, 0.0], [0.0, NV[0], DV[0]], [0.0, NV[1], DV[1]]]); assert abs(np.linalg.det(Mx) - 1.0) < 1e-9
    for xs in XS:
        for zk in (62.0, 90.0):
            i0 = len(G.F_); G.box(xs - 2.0, xs + 2.0, -2.0, a_tube + 0.3, -1.4, 1.4, P + '_clamp', 'graphite', IC); bk = zb(zk)
            xf_from(i0, Mx, [0.0, *(np.array(PB_) + bk * DV)])
    return {'version': 'B bent-tube work seat', 'tubes': {'r': RT, 'centresX': list(XS), 'sidePath': {'top': PT_, 'bend': PB_, 'front': PF_, 'foot': PL_, 'radii': [4.0, 4.5]}, 'rearLeg': [RL0, RL1],
            'cross': [{'y': -194.0, 'z': 38.4}, {'y': round(float(pc[0]), 2), 'z': zc}], 'reclineDeg': round(math.degrees(math.atan2(-DV[0], DV[1])), 2)},
            'seatPad': {'board': {'x': [498.0, 542.0], 'y': [-224.8, -186.5], 'z': [39.8, 40.8]}, 'cushion': {'x': [497.4, 542.6], 'y': [-225.6, -184.4], 'top': [45.0, 46.0]}},
            'backPad': {'z': [52.0, 99.5], 'frontOffPostCm': round(af, 2)}, 'feet': {'plates': '8.4 x 6.4 x 0.9 (0.3 into the deck), socket r 2.5, two bolts each', 'at': [[xs, y] for xs in XS for y in (PL_[0], RL1[0])]},
            'reads': 'from the walk: two bright tube loops behind and under two separate dark pads, four legs on bolted foot plates; open under the seat',
            'loadPath': 'cushions -> boards -> rails / posts -> front legs + rear legs -> foot plates -> bolts into the deck'}
for tag, fn in (('WSA', version_A), ('WSB', version_B)): save(tag, fn())
LAY['notes'] = {'base': 'candidate-duty-console-b data/pieces.npz (Interior_Crew d05a4562; Interior_Sample ce54238f)', 'envelope': 'old seat + back boxes x 496..544, y -238..-182, z -0.6..104',
                'seatedEye': [520.0, -206.0, 118.0], 'operator': 'faces +y (window); right hand on -x'}
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o) if isinstance(o, tuple) else str(o))
print('WS_LAYOUT ok')
