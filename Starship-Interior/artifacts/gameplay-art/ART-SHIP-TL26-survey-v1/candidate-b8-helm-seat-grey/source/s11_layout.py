# TL26 helm swivel seat, revision 1 of version A (Claude): only the piece neck_plate of SM_TL26_HelmSeat changes.
# In B7 the plate was drawn 1.2 cm thick on the wrong side of its line: its front face stood 1.10 cm behind the back shell and 0.92 cm behind the headrest shell (engineering, native mesh).
# Now: the plate between the two shells is kept as it was (same line, thickness, width, Z 100..114 with the bends just outside that span), and each end turns forward (+X) in a short bend
# into a mounting foot that follows the shell it sits on (across and along) and is let 0.1 cm into it. Back shell, headrest, spine and everything else of B7 unchanged.
# Usage: python s11_layout.py <B7 pieces.npz> <out dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, prism, X, Y, Z
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); PT = 'SM_TL26_HelmSeat'; PX, PY = 1010.0, -230.0
Q = lambda piece, zone, pts, hint: F(PT, piece, zone, pts, hint)
W = lambda a, u, z: np.array([PX + a, PY + u, z], float)
ss = lambda e0, e1, v: 0.0 if v <= e0 else (1.0 if v >= e1 else (lambda t: t * t * (3 - 2 * t))((v - e0) / (e1 - e0)))
# ---- the two shell back surfaces of B7, exactly as s10_layout.py draws them (seat frame a, u, z)
Z0, Z1 = 50.0, 108.0
wid = lambda z: float(np.interp(z, [50, 58, 70, 84, 96, 102, 105, 107, 108], [22.0, 21.6, 20.8, 23.6, 26.6, 27.2, 26.4, 24.0, 21.0]))
base = lambda z: -27.0 - 0.095 * (z - Z0) + 1.6 * math.exp(-((z - 74.0) / 9.0) ** 2)
back = lambda u, z: (lambda s: base(z) + 2.4 * s * s + 3.4 * ss(0.84, 1.0, abs(s)) + 3.4 * ss(0.9, 1.0, (z - Z0) / (Z1 - Z0)))(u / wid(z))
HZ0, HZ1, HW = 109.0, 126.0, 14.0
hw = lambda z: HW * math.sqrt(max(0.0, 1.0 - max(0.0, (abs(z - (HZ0 + HZ1) / 2) - 5.5) / 3.0) ** 2)) + 0.01
hback = lambda u, z: (lambda s: -33.0 - 0.06 * (z - HZ0) + 1.4 * s * s + 2.4 * ss(0.82, 1.0, abs(s)) + 2.0 * ss(0.85, 1.0, abs((z - (HZ0 + HZ1) / 2) / ((HZ1 - HZ0) / 2)))) (u / hw(z))
# ---- B7 neck plate: line from (base(100) - 1.1, 100) to (hback(0, 114) - 1.1, 114), 1.2 cm thick on the -a side of that line (= its front face is the line), 8 cm wide
LA = (base(100.0) - 1.1, 100.0); LB = (hback(0.0, 114.0) - 1.1, 114.0); TH, HU, EMB = 1.2, 4.0, 0.1
line_a = lambda z: LA[0] + (LB[0] - LA[0]) * (z - LA[1]) / (LB[1] - LA[1])
D = dict(np.load(BASE)); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str)
old = np.flatnonzero((part0 == PT) & (piece0 == 'neck_plate')); assert len(old) == 6, len(old)
OLDP = np.concatenate([D['pts'][off[i]:off[i + 1]] for i in old]); assert abs(OLDP[:, 0].max() - (PX + LA[0])) < 1e-6 and abs(OLDP[:, 2].max() - 114.0) < 1e-6 and abs(OLDP[:, 0].min() - (PX + LB[0] - TH * 14.0 / math.hypot(14.0, LB[0] - LA[0]))) < 1e-3, 'B7 plate not where expected'
sys.path.insert(0, HERE); import b2_kit as K
def shell_tris(piece):
    T = []
    for i in np.flatnonzero((part0 == PT) & (piece0 == piece)):
        P = D['pts'][off[i]:off[i + 1]]
        for k in range(1, len(P) - 1): T.append([P[0], P[k], P[k + 1]])
    return np.array(T, float)
def on_mesh(T, guess):
    """the shell back surface as the mesh has it (not the formula): first hit of a ray from behind along +X"""
    def f(u, z):
        t, k = K.ray_first(W(-80.0, u + 1e-4, z + 1e-4), np.array([1.0, 0.0, 0.0]), T); assert t is not None, (u, z); return -80.0 + t
    return f
TB, THd = shell_tris('back_shell_rnd'), shell_tris('headrest_shell_rnd')
def foot(zs, surf, us=(-4.1, -2.0, 0.0, 2.0, 4.1)):
    """mounting foot: its front face follows the shell back surface `surf` (across u and along z) and stands EMB in front of it (= let into the shell); 1.2 cm thick behind.
    2 mm wider each side than the plate, so that the plate's side faces running into it are never coplanar with the foot's"""
    Fr = [[W(surf(u, z) + EMB, u, z) for z in zs] for u in us]; Bk = [[W(surf(u, z) + EMB - TH, u, z) for z in zs] for u in us]
    for i in range(len(us) - 1):
        for j in range(len(zs) - 1):
            Q('neck_plate', 'alloy', [Fr[i][j], Fr[i + 1][j], Fr[i + 1][j + 1], Fr[i][j + 1]], X); Q('neck_plate', 'alloy', [Bk[i][j], Bk[i + 1][j], Bk[i + 1][j + 1], Bk[i][j + 1]], -X)
    for j in range(len(zs) - 1): Q('neck_plate', 'alloy', [Fr[0][j], Fr[0][j + 1], Bk[0][j + 1], Bk[0][j]], -Y); Q('neck_plate', 'alloy', [Fr[-1][j], Fr[-1][j + 1], Bk[-1][j + 1], Bk[-1][j]], Y)
    for j, hz in ((0, -Z), (len(zs) - 1, Z)):
        for i in range(len(us) - 1): Q('neck_plate', 'alloy', [Fr[i][j], Fr[i + 1][j], Bk[i + 1][j], Bk[i][j]], hz)
    return Fr, Bk
FB0, FB1, FH0, FH1 = 92.5, 99.0, 115.0, 121.5                                                       # the feet: on the back shell Z 92.5..99, on the headrest shell Z 115..121.5
SB, SHd = on_mesh(TB, back), on_mesh(THd, hback); foot(list(np.linspace(FB0, FB1, 4)), SB); foot(list(np.linspace(FH0, FH1, 4)), SHd)
# ---- plate with its two bends: one mitred polyline (front face), 1.2 cm behind it; its ends run 0.5 cm into the feet so that no seam is left
def mitred(pts, t):
    L = [np.array(p, float) for p in pts]; Dd = [(L[i + 1] - L[i]) / np.linalg.norm(L[i + 1] - L[i]) for i in range(len(L) - 1)]; N = [np.array([-d[1], d[0]]) for d in Dd]; M = []
    for i in range(len(L)):
        if i == 0: n = N[0]
        elif i == len(L) - 1: n = N[-1]
        else: n = N[i - 1] + N[i]; n = n / np.linalg.norm(n); n = n / float(n @ N[i])
        M.append(L[i] + n * t)
    return L + M[::-1]
BEND = [(SB(0.0, FB1 - 0.5) + EMB - 0.25, FB1 - 0.5), (line_a(LA[1]), LA[1]), (line_a(LB[1]), LB[1]), (SHd(0.0, FH0 + 0.5) + EMB - 0.25, FH0 + 0.5)]   # into the lower foot, up the B7 line, into the upper foot
OUT = mitred(BEND, TH); assert all(np.cross(np.r_[np.array(BEND[i + 1]) - np.array(BEND[i]), 0], np.r_[np.array(OUT[-1 - i]) - np.array(BEND[i]), 0])[2] > 0 for i in range(len(BEND) - 1)), 'thickness must lie behind the front line (-a)'
nS = len(BEND); CC = [[i, i + 1, 2 * nS - 2 - i, 2 * nS - 1 - i] for i in range(nS - 1)]
prism(PT, 'neck_plate', 'alloy', [(PX + a, z) for a, z in OUT], (0, 0, 0), X, Z, Y, PY - HU, PY + HU, concave_caps=CC)
new = G.FACES; assert {f_['piece'] for f_ in new} == {'neck_plate'}
keep = np.flatnonzero(~np.isin(np.arange(len(n0)), old))
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]].astype(n0.dtype), pts=np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep] + [f_['pts'] for f_ in new]),
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[zone0[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
seat0 = np.flatnonzero(part0 == PT); t0 = int(sum(n0[seat0] - 2)); t1 = t0 - int(sum(n0[old] - 2)) + int(sum(len(f_['pts']) - 2 for f_ in new))
INFO = {'schema': 'tl26-helm-seat/1', 'variant': 'A (thin shell), revision 1: neck plate feet', 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0; seat authored at t0 (facing +X)',
        'reissue': {PT: {'base': 'candidate-b7-helm-seat-shell', 'droppedPieces': ['neck_plate'], 'droppedFaces': int(len(old)), 'newFaces': len(new), 'newPieces': ['neck_plate'], 'trianglesBase': t0, 'triangles': t1}},
        'neckPlate': {'b7Line': {'bottomAZ': [round(LA[0], 4), LA[1]], 'topAZ': [round(LB[0], 4), LB[1]], 'thicknessCm': TH, 'widthCm': 2 * HU, 'note': 'kept: Z 100..114 unchanged; B7 front face 1.10 cm behind the back shell and 0.92 cm behind the headrest shell'},
                      'bends': {'polylineAZ': [[round(a, 4), z] for a, z in BEND], 'note': 'each end turns forward (+X) into its foot and runs 0.5 cm into it'},
                      'feet': {'backShell': {'z': [FB0, FB1], 'widthCm': 8.2, 'thicknessCm': TH, 'intoTheShellCm': EMB, 'follows': 'the back shell surface as meshed (rays along +X onto back_shell_rnd), 5 x 4 points, across u -4.1..4.1 and along Z'},
                               'headrestShell': {'z': [FH0, FH1], 'widthCm': 8.2, 'thicknessCm': TH, 'intoTheShellCm': EMB, 'follows': 'the headrest shell surface as meshed (rays onto headrest_shell_rnd), 5 x 4 points'}}},
        'triangles': {'seatB7': t0, 'seat': t1}}
json.dump(INFO, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('S11_LAYOUT neck faces', len(old), '->', len(new), 'seat tris', t0, '->', t1)
