# TL26 helm seat, version A, round 2 (Claude): the whole seat redone towards the chosen quality direction (Evidence/TL26HelmSeatB7R1/review/chair-quality-direction.png, right half).
# Base: candidate-b7-r1-helm-seat-neck-feet (R1). Kept face for face from R1: the spine plate with its bolts, the swivel disc and its seal ring. Kept as a relation: the neck plate on the
# B7 line with a mounting foot at each end let 0.1 cm into the shell it sits on (the feet are re-fitted to the new shells by the R1 method).
# New:
#   shell_soft         one continuous thin shell (0.9 cm) from the front edge of the pan, round a concave corner, up the back to rounded top corners; a lip curls up along the pan sides
#                      and forward along the back sides and the top, the whole edge is a half-round bead; on the centre line the back of the shell is the B7 back line (spine, neck plate)
#   cushion_soft /     one upholstery skin laid on the shell inside an even rim: cushion (slight dip at the seat point, soft side bolsters, the front rolling down over the shell edge),
#   back_pad_soft      a crease where it meets the back, the back pad wide at the shoulders, drawn in at the waist and brought forward again below it (lumbar)
#   headrest_*_soft    wide, thin rounded-rectangle shell with a lip and bead; its pad set inside an even narrow rim, its face slightly hollow across
#   armrest_*          per side: a root plate under the pan (bolted, two bolts), a bent upright leaning forward, an elbow pad with a rounded rear end and a rounded front grip,
#                      the grip band (yellow zone 'rail') inside the pad outline between two shallow grooves
# Kept: seat point Z 48, seated eye (1012, -230, 120), pivot (1010, -230), the 0..80 degree swivel, the pedestal (SM_TL26_Interior_Crew, untouched).
# Usage: python t1_layout.py <R1 pieces.npz> <out dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, cyl, prism, X, Y, Z
import b2_kit as K
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); PT = 'SM_TL26_HelmSeat'; PX, PY = 1010.0, -230.0
INFO = {}
def pchip(xs, ys):
    xs = np.asarray(xs, float); ys = np.asarray(ys, float); h = np.diff(xs); dl = np.diff(ys) / h; n = len(xs); m = np.zeros(n); m[0] = dl[0]; m[-1] = dl[-1]
    for k in range(1, n - 1):
        if dl[k - 1] * dl[k] <= 0: m[k] = 0.0
        else: w1 = 2 * h[k] + h[k - 1]; w2 = h[k] + 2 * h[k - 1]; m[k] = (w1 + w2) / (w1 / dl[k - 1] + w2 / dl[k])
    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1]); k = np.clip(np.searchsorted(xs, x) - 1, 0, n - 2); t = (x - xs[k]) / h[k]
        return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[k] + (t ** 3 - 2 * t ** 2 + t) * h[k] * m[k] + (-2 * t ** 3 + 3 * t ** 2) * ys[k + 1] + (t ** 3 - t ** 2) * h[k] * m[k + 1]
    return f
ssm = lambda e0, e1, v: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0.0, 1.0))
def E(x, p=2.2):
    """soft edge: 0 at the outline with a vertical tangent, 1 from x = 1 on (quarter super-ellipse)"""
    x = np.clip(np.asarray(x, float), 0.0, 1.0); return (1.0 - (1.0 - x) ** p) ** (1.0 / p)
def seg_dist(P, S):
    """distance from points P (n, 2) to polyline segments S (m, 2, 2)"""
    a = S[:, 0][None]; b = S[:, 1][None]; ab = b - a; ap = P[:, None, :] - a; t = np.clip((ap * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1); q = a + ab * t[..., None]
    return np.sqrt(((P[:, None, :] - q) ** 2).sum(-1)).min(1)
# ---------------------------------------------------------------- panels: a surface over a centre line in the (a, z) plane, lateral u = s w(L)
class Panel:
    def __init__(s, C, w, L0, L1, dish, lip_c, lip_d, roll, closed, th=0.9):
        s.C, s.w, s.L0, s.L1, s.dish, s.LC, s.LD, s.roll, s.closed, s.TH = C, w, L0, L1, dish, lip_c, lip_d, roll, closed, th; s.lipk = lambda L: 1.0
        Ls = np.linspace(L0, L1, 700); ws = w(Ls); left = np.c_[-ws, Ls]; right = np.c_[ws, Ls][::-1]; top = np.c_[np.linspace(-ws[-1], ws[-1], 60), np.full(60, L1)]; bot = np.c_[np.linspace(ws[0], -ws[0], 60), np.full(60, L0)]
        loop = [left, top, right] + ([bot] if closed else []); P = np.concatenate(loop); s.SEG = np.stack([P[:-1], P[1:]], 1)
    def dist(s, u, L):
        u = np.asarray(u, float); L = np.asarray(L, float); return seg_dist(np.c_[u.ravel(), L.ravel()], s.SEG).reshape(u.shape)
    def H(s, u, L):
        w = s.w(L); sq = (np.asarray(u) / w) ** 2; d = s.dist(u, L); h = s.dish(L) * sq + s.LC * s.lipk(L) * (1 - np.clip(d / s.LD, 0, 1)) ** 2
        if s.roll: h = h - s.roll[0] * (1 - np.clip((np.asarray(L) - s.L0) / s.roll[1], 0, 1)) ** 2
        return h
    def back(s, u, L):
        u = np.asarray(u, float); L = np.asarray(L, float); a, z, na, nz = s.C(L); h = s.H(u, L); return np.stack([PX + a + na * h, PY + u, z + nz * h], -1)
    def nrm(s, u, L, e=0.02):
        u = np.asarray(u, float); L = np.asarray(L, float); du = s.back(u + e, L) - s.back(u - e, L); dL = s.back(u, L + e) - s.back(u, L - e); n = np.cross(du, dL); n = n / np.linalg.norm(n, axis=-1)[..., None]
        a, z, na, nz = s.C(L); ref = np.stack([na, np.zeros_like(na), nz], -1); return n * np.sign((n * ref).sum(-1))[..., None]
    def front(s, u, L): return s.back(u, L) + s.TH * s.nrm(u, L)
def quads(piece, zone, P, hint_sign=1.0, keep=None, zone_fn=None):
    """grid P[i][j] (rows i, columns j) of 3D points -> quads; visible side = hint_sign x the grid normal"""
    P = np.asarray(P, float); ni, nj = P.shape[:2]; n_ = 0
    for i in range(ni - 1):
        for j in range(nj - 1):
            if keep is not None and not keep[i, j]: continue
            q = [P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]]; nv = np.cross(q[2] - q[0], q[3] - q[1])
            if np.linalg.norm(nv) < 1e-9: continue
            F(PT, piece, zone_fn(i, j) if zone_fn else zone, q, hint_sign * nv); n_ += 1
    return n_
def bead(piece, zone, B, Fr, O, th, seg=4):
    """half-round edge between the back loop B and the front loop Fr (same order), bulging along O"""
    c = (B + Fr) / 2; R = [c + math.cos(k * math.pi / seg) * (B - c) + math.sin(k * math.pi / seg) * O * th / 2 for k in range(seg + 1)]
    for k in range(seg):
        for m in range(len(B) - 1):
            q = [R[k][m], R[k][m + 1], R[k + 1][m + 1], R[k + 1][m]]; F(PT, piece, zone, q, O[m] + O[m + 1])
def shell_and_pad(pn, rows, cols, piece_shell, inset, pad_rows, pad_cols, T, Ef, piece_pad, hidden_margin=0.8):
    """the shell of a panel (back face, front face where not under the pad, bead all round) and its pad (a height field inside an even rim)"""
    Lg, Ug = np.meshgrid(rows, cols, indexing='ij'); Ug = Ug * pn.w(Lg)
    B = pn.back(Ug, Lg); Fr = pn.front(Ug, Lg); quads(piece_shell, 'liner', B, -1.0)
    # the pad outline: the shell outline moved in by `inset` (sides, top and for a closed panel the bottom); its rows start at pad_rows[0]
    def wp(L):
        L = np.atleast_1d(np.asarray(L, float)); lo = np.zeros_like(L); hi = pn.w(L).copy()
        for _ in range(40):
            mid = (lo + hi) / 2; ok = pn.dist(mid, L) >= inset - 1e-6; lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
        return lo
    Lp, Sp = np.meshgrid(pad_rows, pad_cols, indexing='ij'); W_ = wp(Lp.ravel()).reshape(Lp.shape); Up = Sp * W_
    # the pad rises along the centre-line normal (up on the pan, forward on the back), not the local shell normal: a height field that cannot fold where the shell curls
    a_, z_, na_, nz_ = pn.C(Lp); CN = np.stack([na_, np.zeros_like(na_), nz_], -1)
    dp = np.maximum(pn.dist(Up, Lp) - inset, 0.0); h = 0.12 + T(Sp, Lp) * Ef(dp, Lp, Sp); PP = pn.front(Up, Lp) + h[..., None] * CN
    # front quads hidden under the pad are left out (all four corners well inside the pad outline)
    din = pn.dist(Ug, Lg) - inset; inside = (din > hidden_margin) & (Lg > pad_rows[0] + hidden_margin) & (Lg < pad_rows[-1] - hidden_margin)
    keep = ~(inside[:-1, :-1] & inside[1:, :-1] & inside[:-1, 1:] & inside[1:, 1:]); quads(piece_shell, 'liner', Fr, 1.0, keep=keep)
    # bead all round: row 0 -> last column -> last row reversed -> first column reversed (back to the start)
    ni, nj = B.shape[:2]; loop = [(0, j) for j in range(nj)] + [(i, nj - 1) for i in range(1, ni)] + [(ni - 1, j) for j in range(nj - 2, -1, -1)] + [(i, 0) for i in range(ni - 2, -1, -1)]
    BL = np.array([B[i, j] for i, j in loop]); FL = np.array([Fr[i, j] for i, j in loop]); NL = np.array([pn.nrm(np.array(Ug[i, j]), np.array(Lg[i, j])) for i, j in loop]); ctr = B.reshape(-1, 3).mean(0)
    # the loop is closed (last point = first): tangents by central differences with wrap-around, so the start corner gets no kink
    Bc = BL[:-1]; TG = np.roll(Bc, -1, axis=0) - np.roll(Bc, 1, axis=0); TG = np.r_[TG, TG[:1]]; O = np.cross(TG, NL); O = O / np.linalg.norm(O, axis=1)[:, None]
    inner = np.array([B[min(max(i, 1), ni - 2), min(max(j, 1), nj - 2)] for i, j in loop]); O = O * np.sign(((BL - inner) * O).sum(1))[:, None]
    bead(piece_shell, 'liner', BL, FL, O, pn.TH)
    return B, Fr, PP, keep, (Lp, Up)
# ---------------------------------------------------------------- R1 pieces kept
D = dict(np.load(BASE)); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); zone0 = D['zone'].astype(str)
old = np.flatnonzero(part0 == PT); KEEP = ('spine', 'spine_bolt'); kept = [i for i in old if piece0[i] in KEEP]
for i in kept: G.FACES.append({'part': PT, 'piece': piece0[i], 'zone': zone0[i], 'pts': D['pts'][off[i]:off[i + 1]].copy()})
nkept = len(G.FACES)
# ---------------------------------------------------------------- the seat shell: centre line pan -> corner -> back
base = lambda z: -27.0 - 0.095 * (np.asarray(z, float) - 50.0) + 1.6 * np.exp(-((np.asarray(z, float) - 74.0) / 9.0) ** 2)
ZB0, ZTOP, PANZ, AF = 53.0, 108.0, 39.2, 22.0
db = lambda z: (base(z + 1e-3) - base(z - 1e-3)) / 2e-3
# concave corner: a near-circular fillet between the pan line (Z 39.2) and the back line below Z 53; equal tangent lengths, Hermite tangents of a circular arc
P1c = np.array([float(base(ZB0)), ZB0]); T1c = np.array([float(db(ZB0)), 1.0]); T1c /= np.linalg.norm(T1c); T0c = np.array([-1.0, 0.0])
tI = (ZB0 - PANZ) / T1c[1]; I_ = P1c - tI * T1c; AC = float(I_[0] + tI); P0c = np.array([AC, PANZ]); ALPHA = math.acos(float(np.clip(T0c @ T1c, -1, 1))); RCOR = tI * math.tan((math.pi - ALPHA) / 2); KH = 4 * math.tan(ALPHA / 4) * RCOR
def herm(t):
    t = np.asarray(t, float)[..., None]; return (2 * t ** 3 - 3 * t ** 2 + 1) * P0c + (t ** 3 - 2 * t ** 2 + t) * KH * T0c + (-2 * t ** 3 + 3 * t ** 2) * P1c + (t ** 3 - t ** 2) * KH * T1c
pan_pts = np.c_[np.linspace(AF, AC, 400), np.full(400, PANZ)]; cor_pts = herm(np.linspace(0, 1, 300)); zb = np.linspace(ZB0, ZTOP + 0.6, 700); back_pts = np.c_[base(zb), zb]
CL = np.concatenate([pan_pts, cor_pts[1:], back_pts[1:]]); SL = np.r_[0, np.cumsum(np.linalg.norm(np.diff(CL, axis=0), axis=1))]
TGc = np.gradient(CL, SL, axis=0); TGc /= np.linalg.norm(TGc, axis=1)[:, None]; NMc = np.c_[TGc[:, 1], -TGc[:, 0]]
L_pan = float(SL[399]); L_cor = float(SL[399 + 299]); L_of_z = lambda z: np.interp(z, back_pts[:, 1], SL[399 + 299:]); L_TOP = float(L_of_z(ZTOP))
def Cb(L):
    L = np.asarray(L, float); return np.interp(L, SL, CL[:, 0]), np.interp(L, SL, CL[:, 1]), np.interp(L, SL, NMc[:, 0]), np.interp(L, SL, NMc[:, 1])
rad = np.abs(1.0 / np.maximum(np.linalg.norm(np.gradient(TGc, SL, axis=0), axis=1), 1e-9)); INFO['cornerMinRadiusCm'] = round(float(rad[399:699].min()), 2)
RF, RT, ZSH = 4.0, 7.0, 101.0                                                                                       # front corners (plan) radius 4; top corners radius 7 from Z 101
WK = [(RF, 23.0), (12.0, 23.4), (24.0, 23.8), (L_pan, 24.0), ((L_pan + L_cor) / 2, 23.9), (L_cor, 23.0)] + [(float(L_of_z(z)), v) for z, v in ((60, 21.8), (66, 20.9), (74, 20.4), (84, 22.0), (92, 24.6), (96, 26.2), (99, 26.75), (ZSH, 26.8))]
wmid = pchip([k for k, v in WK], [v for k, v in WK]); L_SH = float(L_of_z(ZSH))
def wb(L):
    L = np.asarray(L, float); zt = np.interp(L, SL[399 + 299:], back_pts[:, 1]); out = wmid(L)
    out = np.where(L < RF, 23.0 - RF + np.sqrt(np.maximum(RF ** 2 - (RF - L) ** 2, 0.0)), out)
    return np.where(L > L_SH, 26.8 - RT + np.sqrt(np.maximum(RT ** 2 - (zt - ZSH) ** 2, 0.0)), out)
dish_b = lambda L: 1.2 + 1.2 * ssm(L_pan, L_cor, L)
# the pan rim is lower at the front corners, where the cushion rolls over
SH = Panel(Cb, wb, 0.0, L_TOP, dish_b, 3.4, 4.0, (1.5, 6.0), closed=False); SH.lipk = lambda L: 0.4 + 0.6 * ssm(2.0, 12.0, L)
th_ = np.radians(np.linspace(0, 90, 7)); rows_front = list(RF - RF * np.cos(th_)); rows_pan = [5.5, 7.5, 10.0, 13.5, 17.0, 20.5, 24.0, 27.5, 31.0, 34.5, L_pan]
rows_cor = list(np.linspace(L_pan, L_cor, 9)[1:]); rows_back = [float(L_of_z(z)) for z in np.arange(56.0, 100.0, 3.0)]; rows_top = [float(L_of_z(ZSH + RT * math.sin(t))) for t in np.radians(np.linspace(0, 90, 9))]
ROWS = np.unique(np.round(np.r_[rows_front, rows_pan, rows_cor, rows_back, rows_top], 6)); COLS = np.array([-1, -0.985, -0.955, -0.915, -0.865, -0.8, -0.72, -0.62, -0.5, -0.34, -0.17, 0])
COLS = np.r_[COLS, -COLS[-2::-1]]
# upholstery: one skin; cushion from the front edge to the crease in the corner, back pad above it
INS = 1.0; L_CR = L_pan + 0.55 * (L_cor - L_pan)
TK = [(0.3, 7.3), (4.0, 7.9), (10.0, 8.0), (18.0, 7.9), (26.0, 7.78), (33.0, 7.95), (L_pan - 1.0, 8.0), (L_pan + 2.0, 7.0), (L_CR - 2.5, 4.2), (L_CR, 2.3), (L_CR + 2.5, 2.6), (float(L_of_z(55.5)), 3.4)] + \
     [(float(L_of_z(z)), v) for z, v in ((60, 4.6), (65, 5.2), (74, 3.9), (84, 3.6), (94, 4.3), (101, 4.0), (106.5, 3.6))]
# the seat point (u 0, a -4, L 26) is set to Z 48.0: the cushion keys are shifted together so that the skin there lands on 48.0
zf_ = SH.front(np.array(0.0), np.array(26.0)); nz_ = SH.C(np.array(26.0))[3]; dT = (48.0 - float(zf_[2])) / float(nz_) - 0.12 - 7.78
TK = [(k, v + dT) if k <= L_pan + 2.0 else (k, v) for k, v in TK]; INFO['cushionShiftCm'] = round(dT, 4)
TL = pchip([k for k, v in TK], [v for k, v in TK])
def T_up(S_, L):
    cw = 1 - ssm(L_pan, L_pan + 4.0, L); bw = ssm(L_CR + 2.0, L_CR + 8.0, L); return TL(L) + 1.5 * ssm(0.35, 0.78, np.abs(S_)) * cw + 0.6 * ssm(0.5, 0.85, np.abs(S_)) * bw
def E_up(dp, L, S_): return E(dp / 2.6) * E((np.asarray(L) - 0.3) / 4.5)
L_PT = L_TOP - INS; th2 = np.radians(np.linspace(0, 90, 8)); RTp = RT - INS
prow = np.unique(np.round(np.r_[[0.3, 0.45, 0.8, 1.4, 2.2, 3.2, 4.4, 5.8, 7.5], [r for r in ROWS if 8.0 < r < L_of_z(ZSH)], [L_CR - 1.2, L_CR, L_CR + 1.2],
                                [float(L_of_z(ZSH + RTp * math.sin(t))) for t in th2]], 6)); prow = prow[prow <= L_PT + 1e-9]
pcol = np.array([-1, -0.99, -0.97, -0.94, -0.9, -0.85, -0.78, -0.68, -0.55, -0.38, -0.19, 0]); pcol = np.r_[pcol, -pcol[-2::-1]]
Bsh, Fsh, PUP, keep_sh, _ = shell_and_pad(SH, ROWS, COLS, 'shell_soft', INS, prow, pcol, T_up, E_up, None)
nrow_c = int(np.searchsorted(prow, L_CR))
quads('cushion_soft', 'seat', PUP[:nrow_c + 1], 1.0); quads('back_pad_soft', 'seat', PUP[nrow_c:], 1.0)
# seat point: the skin at u 0, a -4 (L 26) is Z 48.0
zs = float(SH.front(np.array(0.0), np.array(26.0))[2] + (0.12 + TL(26.0)) * SH.C(np.array(26.0))[3]); INFO['seatPointZ'] = round(zs, 4)
# ---------------------------------------------------------------- headrest: rounded rectangle, 30 x 16 cm, corner radius 5.5
HZ0, HZ1, HA, HR = 109.4, 125.3, 15.0, 5.5; HB_ = (HZ1 - HZ0) / 2; hb0 = lambda z: -33.0 - 0.06 * (np.asarray(z, float) - 109.0); hn = np.array([1.0, 0.06]) / math.hypot(1.0, 0.06)
def Ch(L):
    z = HZ0 + np.asarray(L, float); return hb0(z), z, np.full_like(z, hn[0]), np.full_like(z, hn[1])
def wh(L):
    L = np.asarray(L, float); e = np.maximum(np.abs(L - HB_) - (HB_ - HR), 0.0); return HA - HR + np.sqrt(np.maximum(HR ** 2 - e ** 2, 0.0))
HP = Panel(Ch, wh, 0.0, 2 * HB_, lambda L: 1.0 + 0 * np.asarray(L, float), 2.2, 2.8, None, closed=True)
ang = np.radians(np.linspace(0, 90, 8)); hrows = np.unique(np.round(np.r_[HR - HR * np.cos(ang), np.linspace(HR, 2 * HB_ - HR, 4), 2 * HB_ - HR + HR * np.sin(ang)], 6))
hcols = np.array([-1, -0.985, -0.95, -0.9, -0.82, -0.7, -0.52, -0.27, 0]); hcols = np.r_[hcols, -hcols[-2::-1]]; HI = 0.85; HRp = HR - HI
hprow = np.unique(np.round(np.r_[HI + HRp - HRp * np.cos(ang), np.linspace(HR, 2 * HB_ - HR, 4), 2 * HB_ - HR + HRp * np.sin(ang)], 6))
Bh, Fh, PH, keep_h, _ = shell_and_pad(HP, hrows, hcols, 'headrest_shell_soft', HI, hprow, hcols, lambda S_, L: 2.9 + 0.8 * S_ ** 2, lambda dp, L, S_: E(dp / 2.0), None)
quads('headrest_pad_soft', 'seat', PH, 1.0)
# ---------------------------------------------------------------- neck plate on the B7 line, feet re-fitted onto the new shells (R1 method)
def tris_of(piece):
    T = []
    for f_ in G.FACES:
        if f_['piece'] == piece:
            P = f_['pts']
            for k in range(1, len(P) - 1): T.append([P[0], P[k], P[k + 1]])
    return np.array(T, float)
W = lambda a, u, z: np.array([PX + a, PY + u, z], float)
def on_mesh(T):
    def f(u, z):
        t, k = K.ray_first(W(-80.0, u + 1e-4, z + 1e-4), np.array([1.0, 0.0, 0.0]), T); assert t is not None, (u, z); return -80.0 + t
    return f
LA = (float(base(100.0)) - 1.1, 100.0); LB = (float(hb0(114.0)) - 1.1, 114.0); TH, HU, EMB = 1.2, 4.0, 0.1
line_a = lambda z: LA[0] + (LB[0] - LA[0]) * (z - LA[1]) / (LB[1] - LA[1])
TB, THd = tris_of('shell_soft'), tris_of('headrest_shell_soft'); SB, SHd = on_mesh(TB), on_mesh(THd)
def foot(zs, surf, us=(-4.1, -2.0, 0.0, 2.0, 4.1)):
    Fr = [[W(surf(u, z) + EMB, u, z) for z in zs] for u in us]; Bk = [[W(surf(u, z) + EMB - TH, u, z) for z in zs] for u in us]
    for i in range(len(us) - 1):
        for j in range(len(zs) - 1):
            F(PT, 'neck_plate', 'alloy', [Fr[i][j], Fr[i + 1][j], Fr[i + 1][j + 1], Fr[i][j + 1]], X); F(PT, 'neck_plate', 'alloy', [Bk[i][j], Bk[i + 1][j], Bk[i + 1][j + 1], Bk[i][j + 1]], -X)
    for j in range(len(zs) - 1): F(PT, 'neck_plate', 'alloy', [Fr[0][j], Fr[0][j + 1], Bk[0][j + 1], Bk[0][j]], -Y); F(PT, 'neck_plate', 'alloy', [Fr[-1][j], Fr[-1][j + 1], Bk[-1][j + 1], Bk[-1][j]], Y)
    for j, hz in ((0, -Z), (len(zs) - 1, Z)):
        for i in range(len(us) - 1): F(PT, 'neck_plate', 'alloy', [Fr[i][j], Fr[i + 1][j], Bk[i + 1][j], Bk[i][j]], hz)
FB0, FB1, FH0, FH1 = 92.5, 99.0, 115.0, 121.5
foot(list(np.linspace(FB0, FB1, 4)), SB); foot(list(np.linspace(FH0, FH1, 4)), SHd)
def mitred(pts, t):
    L = [np.array(p, float) for p in pts]; Dd = [(L[i + 1] - L[i]) / np.linalg.norm(L[i + 1] - L[i]) for i in range(len(L) - 1)]; N = [np.array([-d[1], d[0]]) for d in Dd]; M = []
    for i in range(len(L)):
        if i == 0: n = N[0]
        elif i == len(L) - 1: n = N[-1]
        else: n = N[i - 1] + N[i]; n = n / np.linalg.norm(n); n = n / float(n @ N[i])
        M.append(L[i] + n * t)
    return L + M[::-1]
BEND = [(SB(0.0, FB1 - 0.5) + EMB - 0.25, FB1 - 0.5), (line_a(LA[1]), LA[1]), (line_a(LB[1]), LB[1]), (SHd(0.0, FH0 + 0.5) + EMB - 0.25, FH0 + 0.5)]
OUT = mitred(BEND, TH); nS = len(BEND); CC = [[i, i + 1, 2 * nS - 2 - i, 2 * nS - 1 - i] for i in range(nS - 1)]
prism(PT, 'neck_plate', 'alloy', [(PX + a, z) for a, z in OUT], (0, 0, 0), X, Z, Y, PY - HU, PY + HU, concave_caps=CC)
# ---------------------------------------------------------------- swivel drum: wider than the pedestal so that it reads between the pan and the post; let 0.5 cm into the pan
# at the middle (the pan is dished across: 0.03 cm at |u| 14.5); dark seal ring at its foot, eight bolt heads round its side. The spine still runs under the pan into it.
DR, DZ0, DZ1 = 14.5, 37.7, 39.7
from b2_shape import annulus
cyl(PT, 'swivel_drum_rnd', 'alloy', W(0, 0, DZ0), W(0, 0, DZ1), DR, 32, caps=(True, False)); cyl(PT, 'swivel_seal_rnd', 'gasket', W(0, 0, DZ0), W(0, 0, DZ0 + 0.6), DR + 0.5, 32, caps=(False, False))
annulus(PT, 'swivel_seal_rnd', 'gasket', W(0, 0, DZ0), Z, DR, DR + 0.5, 32, -Z); annulus(PT, 'swivel_seal_rnd', 'gasket', W(0, 0, DZ0 + 0.6), Z, DR, DR + 0.5, 32, Z)
for k in range(8):
    t = 2 * math.pi * (k + 0.5) / 8; d = np.array([math.cos(t), math.sin(t), 0.0]); c = W(0, 0, 38.85) + d * (DR - 0.05); cyl(PT, 'swivel_bolt', 'gasket', c, c + d * 0.35, 0.45, 6, caps=(False, True))
INFO['swivel'] = {'drumRadius': DR, 'z': [DZ0, DZ1], 'sealRadius': DR + 0.5, 'bolts': 8, 'onPedestal': 'pedestal top Z 37.5 (0.2 cm below), pedestal untouched'}
# ---------------------------------------------------------------- armrests
UC, PHW, PZB, PZT, AR0, AR1, RRr, RFr = 28.0, 2.8, 62.0, 65.8, -13.0, 21.0, 2.6, 3.4; PZC, PHH = (PZB + PZT) / 2, (PZT - PZB) / 2; GR = (13.0, 17.0)
def pad_scale(a):
    a = np.asarray(a, float); s = E((a - AR0) / RRr, 2.0) * E((AR1 - a) / RFr, 2.0)
    for g in GR: s = s * (1 - 0.06 * np.exp(-((a - g) / 0.22) ** 2))
    return s
ang = np.radians(np.linspace(0, 90, 7)[1:]); gro = [g + d for g in GR for d in (-0.5, -0.22, 0.0, 0.22, 0.5)]
ar = np.unique(np.round(np.r_[AR0 + RRr * (1 - np.cos(ang)), np.arange(AR0 + RRr + 2.6, GR[0] - 0.6, 2.6), gro, [15.0], AR1 - RFr * (1 - np.cos(ang))], 6)); ar = ar[(ar > AR0) & (ar < AR1)]
NSEG = 16; phi = np.linspace(0, 2 * np.pi, NSEG, endpoint=False); NE = 2.8; cs, sn = np.cos(phi), np.sin(phi); ex = np.sign(cs) * np.abs(cs) ** (2 / NE); ez = np.sign(sn) * np.abs(sn) ** (2 / NE)
for sg in (-1.0, 1.0):
    sc = pad_scale(ar); R_ = [[W(a, sg * (UC + PHW * k_ * ex[j]), PZC + PHH * k_ * ez[j]) for j in range(NSEG)] for a, k_ in zip(ar, sc)]; zone_of = lambda a: 'rail' if GR[0] - 0.01 <= a <= GR[1] + 0.01 else 'seat'
    for i in range(len(ar) - 1):
        for j in range(NSEG):
            q = [R_[i][j], R_[i][(j + 1) % NSEG], R_[i + 1][(j + 1) % NSEG], R_[i + 1][j]]; c = np.mean(q, 0); ax_ = W((ar[i] + ar[i + 1]) / 2, sg * UC, PZC); F(PT, 'armrest_pad_soft', zone_of((ar[i] + ar[i + 1]) / 2), q, c - ax_)
    for k_, a in ((0, AR0), (len(ar) - 1, AR1)):
        pole = W(a, sg * UC, PZC); hint = -X if k_ == 0 else X
        for j in range(NSEG): F(PT, 'armrest_pad_soft', 'seat', [pole, R_[k_][j], R_[k_][(j + 1) % NSEG]], hint)
    # root plate under the pan: its top follows the pan underside (+0.1 into it) from |u| 13.5 to 20, then runs straight out to |u| 30.2
    RA0, RA1, RT_ = -9.5, -4.5, 1.0
    def under(u):
        Lq = np.array([22.0 - RA0, 22.0 - (RA0 + RA1) / 2, 22.0 - RA1]); return float(max(SH.back(np.full(3, u), Lq)[:, 2]))
    top = [(u, under(u) + 0.1) for u in (15.8, 17.2, 18.6, 20.0)]; top.append((UC + 1.4, top[-1][1]))
    prof = mitred(top, -RT_); nP = len(top); CCr = [[i, i + 1, 2 * nP - 2 - i, 2 * nP - 1 - i] for i in range(nP - 1)]
    prism(PT, 'armrest_root', 'alloy', [(sg * u, z) for u, z in prof], (PX, PY, 0), Y, Z, X, RA0, RA1, concave_caps=CCr)
    for ub in (16.9, 19.1): zb_ = np.interp(ub, [p[0] for p in top], [p[1] for p in top]) - RT_; cyl(PT, 'armrest_root_bolt', 'gasket', W(-7.0, sg * ub, zb_), W(-7.0, sg * ub, zb_ - 0.45), 0.75, 6, caps=(False, True))
    # upright: a bent flat plate in the plane u = UC (1.0 cm thick across u, 3.0 cm deep in the side view), leaning forward, then level under the pad; the line is its
    # front / lower edge, the plate lies behind / above it; foot 0.1 into the root plate, top 0.2 into the pad underside
    zr = top[-1][1] - 0.1; ztop = PZB + 0.2 - 3.0
    up = [(-6.0, zr), (-6.0, 43.0), (0.0, 55.0), (2.0, 57.6), (4.6, ztop), (10.0, ztop)]
    prU = mitred(up, 3.0); nU = len(up); CCu = [[i, i + 1, 2 * nU - 2 - i, 2 * nU - 1 - i] for i in range(nU - 1)]
    prism(PT, 'armrest_bracket', 'alloy', [(PX + a, z) for a, z in prU], (0, 0, 0), X, Z, Y, PY + sg * UC - 0.5, PY + sg * UC + 0.5, concave_caps=CCu)
INFO['armrests'] = {'pad': {'a': [AR0, AR1], 'uCentre': UC, 'halfWidth': PHW, 'z': [PZB, PZT], 'gripBand': list(GR)}, 'root': 'plate under the pan, |u| 15.8..29.4, a -9.5..-4.5, two bolts',
                    'upright': 'bent flat plate 1.0 cm thick, 3.0 cm deep, in the plane |u| = %.1f, leaning forward from a -9 to the pad, level under it from a 4.6 to 10' % UC}
# ---------------------------------------------------------------- write
new = G.FACES[nkept:]; allf = G.FACES; assert {f_['part'] for f_ in allf} == {PT}
keep = np.flatnonzero(part0 != PT)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in allf]].astype(n0.dtype), pts=np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep] + [f_['pts'] for f_ in allf]),
                    part=np.r_[part0[keep], [f_['part'] for f_ in allf]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in allf]], zone=np.r_[zone0[keep], [f_['zone'] for f_ in allf]], isNew=np.r_[np.zeros(len(keep), bool), np.zeros(nkept, bool), np.ones(len(new), bool)])
t0 = int(sum(n0[old] - 2)); t1 = int(sum(len(f_['pts']) - 2 for f_ in allf))
import collections
cnt = collections.Counter(f_['piece'] for f_ in allf); tri = collections.Counter()
for f_ in allf: tri[f_['piece']] += len(f_['pts']) - 2
INFO.update({'shell': {'sheetCm': 0.9, 'lipCm': 3.4, 'lipWidthCm': 4.0, 'halfWidth': {'panFront': 23.0, 'panRear': 24.0, 'waist Z74': 20.4, 'shoulder Z101': 26.8}, 'topCornerRadius': RT, 'frontCornerRadius': RF, 'centreLine': 'pan Z 39.2 a 22..-17, Hermite corner, B7 back line from Z 53 to 108'},
             'upholstery': {'rimCm': INS, 'creaseL': round(L_CR, 2), 'thicknessByL': [[round(k, 2), v] for k, v in TK]}, 'headrest': {'z': [HZ0, HZ1], 'halfWidth': HA, 'cornerRadius': HR, 'rimCm': HI, 'padCm': '2.9 at the middle, 3.7 at the sides (hollow across)'},
             'piecesPolygons': dict(cnt), 'piecesTriangles': dict(tri)})
REISSUE = {PT: {'base': 'candidate-b7-r1-helm-seat-neck-feet', 'droppedPieces': sorted(set(piece0[old].tolist())), 'droppedFaces': int(len(old)), 'newFaces': len(allf), 'newPieces': sorted(set(f_['piece'] for f_ in new)), 'trianglesBase': t0, 'triangles': t1,
                'keptFaceForFace': 'spine, spine_bolt, swivel_disc_rnd, swivel_ring_rnd (%d polygons, dropped and written back unchanged)' % nkept}}
json.dump({'schema': 'tl26-helm-seat/2', 'variant': 'A (thin shell), round 2: whole seat towards the quality direction', 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0; seat authored at t0 (facing +X)', 'reissue': REISSUE, **INFO},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('T1_LAYOUT tris', t0, '->', t1, 'seatPointZ', INFO['seatPointZ'], 'cornerMinR', INFO['cornerMinRadiusCm']); print(dict(tri))
