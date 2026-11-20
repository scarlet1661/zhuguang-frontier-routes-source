# MAIN711 (Claude): full-frame design composite (no annotations) of the north-wall mining feeder on 01-泊位原图.png (MAIN665 / MAIN701 berth-wide
# camera): the MAIN710 recommended cutting end (Ø 5 m drum, boom, portal, receiving hopper, belt rising 15 deg along the wall foot) plus a belt
# head at point 5 and an open receiving bin at the belt end standing on the installed floor; the A-frame wall-side foot on a levelled plinth.
# Checks: floor height under every foot (downward ray), proxy / installed overlaps, installed occluders of the receiving end, visible fall
# (px) between the head and the near bin rim. Composite: per pixel 4x4 rays; proxy sub-samples shaded with a light fitted on the frame's own
# rock00 pixels (L = a + b max(0, n.s)), times a per-part albedo ratio to that rock and a chroma; other sub-samples keep the photo.
# Usage: blender -b -P c1_compose_bl.py -- <site.npz> <params.json> <photo> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PJ, PH, OUT = A[:4]; os.makedirs(OUT, exist_ok=True); PRM = json.load(open(PJ))
rng = np.random.default_rng(711)
S = np.load(NPZ); names = list(S.keys()); T = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
mk = lambda TT: BVHTree.FromPolygons([tuple(p) for p in TT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT))], epsilon=0.0)
BS = mk(T)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z]), float(z)
def floor_z(x, y, z0=4.0):
    h = BS.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 30.0); return (float(h[0][2]), str(pid[h[2]])) if h[0] is not None else (None, None)
# station on the visible cut face (north-wall624): fit the face from rays around the drum's screen position, foot at the floor in front
Z = np.array([0, 0, 1.0]); GT = np.array(PRM['station']['target']); spx = PRM['station']['px']; fpts = []
for xx in range(spx[0] - 12, spx[0] + 13, 3):
    for yy in range(spx[1] - 14, spx[1] + 15, 3):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = BS.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is not None and pid[h[2]] == PRM['station']['facePart']: fpts.append(np.array(h[0]))
fpts = np.array(fpts)
for _ in range(2):
    cc_ = fpts.mean(0); _, _, vt = np.linalg.svd(fpts - cc_); nrm = vt[2]; keep = np.abs((fpts - cc_) @ nrm) < 0.25
    if keep.sum() >= 10: fpts = fpts[keep]
cc_ = fpts.mean(0); _, _, vt = np.linalg.svd(fpts - cc_); nrm = vt[2]; nrm = nrm if nrm @ (E - cc_) > 0 else -nrm
nxy = float(np.linalg.norm(nrm[:2])); n_h = np.r_[nrm[:2] / nxy, 0.0]; t_h = np.cross(Z, n_h)
if proj(GT + t_h * 5)[0][0] < proj(GT)[0][0]: t_h = -t_h
GT = GT - nrm * ((GT - cc_) @ nrm)                                                                  # target onto the fitted plane
zf = floor_z(*(GT[:2] + n_h[:2] * 2.0))[0]; dd = -nrm[2] * (zf - GT[2]) / nxy; O = np.r_[GT[:2] + n_h[:2] * dd, zf]
aface = lambda h: -nrm[2] * h / nxy                                                                # face position (a) at height h above the foot
STATION = {'faceSamples': int(len(fpts)), 'faceNormal': nrm.round(4).tolist(), 'faceFitRmsM': round(float(np.sqrt(np.mean(((fpts - cc_) @ nrm) ** 2))), 3), 'O': O.round(3).tolist(), 'n_h': n_h.round(4).tolist(), 't_h': t_h.round(4).tolist(), 'leanBackPerMetre': round(float(nrm[2] / nxy), 4)}
L = lambda a, b, h: O + n_h * a + t_h * b + Z * h
TR, G = [], []
def hexa(V, g):
    V = [np.array(v, float) for v in V]; cc = sum(V) / 8
    for fc in [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [3, 0, 4, 7], [1, 2, 6, 5]]:
        q = [V[i] for i in fc]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - cc) < 0: q = q[::-1]
        TR.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); G.extend([g, g])
def box(a0, a1, b0, b1, h0, h1, g): hexa([L(a0, b0, h0), L(a1, b0, h0), L(a1, b1, h0), L(a0, b1, h0), L(a0, b0, h1), L(a1, b0, h1), L(a1, b1, h1), L(a0, b1, h1)], g)
def beamP(P0, P1, w, g, side=None):
    ax = P1 - P0; ax /= np.linalg.norm(ax); s = np.cross(ax, Z); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-6 else (side if side is not None else t_h); u = np.cross(s, ax)
    V = [P0 + s * sx * w / 2 + u * sz * w / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [P1 + s * sx * w / 2 + u * sz * w / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hexa([V[0], V[1], V[5], V[4], V[3], V[2], V[6], V[7]], g)
beam = lambda p, q, w, g: beamP(L(*p), L(*q), w, g)
def lump(c, r, g):
    c = np.array(c, float); V = [c + r * np.array(v) * rng.uniform(0.75, 1.25) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -0.8))]
    for (i, j, k) in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
        a, b, e = V[i], V[j], V[k]
        if np.dot(np.cross(b - a, e - a), (a + b + e) / 3 - c) < 0: b, e = e, b
        TR.append([a, b, e]); G.append(g)
C = PRM['cfg']; D = C['drum']; hc, R, W = D['centreH'], D['tipDia'] / 2, D['width']; ac = aface(hc) + R - D['biteDepth']
for k in range(24):                                                                                # drum with tooth ring
    a1, a2 = 2 * math.pi * k / 24, 2 * math.pi * (k + 1) / 24; rr = R - (0 if k % 2 == 0 else D['toothM'])
    q00, q01 = L(ac + rr * math.cos(a1), -W / 2, hc + rr * math.sin(a1)), L(ac + rr * math.cos(a2), -W / 2, hc + rr * math.sin(a2))
    q10, q11 = L(ac + rr * math.cos(a1), W / 2, hc + rr * math.sin(a1)), L(ac + rr * math.cos(a2), W / 2, hc + rr * math.sin(a2)); cL, cR = L(ac, -W / 2, hc), L(ac, W / 2, hc)
    TR.extend([[q00, q01, q11], [q00, q11, q10], [cL, q01, q00], [cR, q10, q11]]); G.extend(['drum'] * 4)
box(ac - 0.5, ac + 0.5, -W / 2 - 0.35, W / 2 + 0.35, hc - 0.5, hc + 0.5, 'hub')
bb0 = C.get('boomFromB', 0.0); btop = list(C['boomTop']); btop[1] = btop[1] + C['mainFrame'].get('bOffset', 0.0) + C['mainFrame'].get('topShift', 0.0)
beam((ac, bb0, hc), tuple(btop), C['boomW'], 'boom')                                                 # r2: the boom leaves from the drum's far end
MF = C['mainFrame']; mb = MF.get('bOffset', 0.0); ts = MF.get('topShift', 0.0)                      # r2: feet fixed, leg tops lean toward the far (+b) side
for b in (-MF['halfSpan'] + mb, MF['halfSpan'] + mb): beam((MF['a'], b, 0.0), (MF['a'], b + ts, MF['h']), MF['legW'], 'frame')
beam((MF['a'], -MF['halfSpan'] + mb + ts - 0.4, MF['h']), (MF['a'], MF['halfSpan'] + mb + ts + 0.4, MF['h']), MF['legW'], 'frame')
if MF.get('tieToBoom'): beam((MF['a'], 0.0, MF['h']), (MF['a'], 0.0, MF['h']), MF['legW'], 'frame')
HP = C['hopper']; hn = HP.get('nearCut', 0.0); hh0 = HP.get('nearRimDrop', 0.0)                       # r2: camera-side hopper wall cut back / lowered
box(HP['a'][0], HP['a'][1], -HP['halfW'] + hn, HP['halfW'], HP['h'][0], HP['h'][1] - hh0, 'hopper')
for b in (-HP['halfW'] + hn + 0.15, HP['halfW'] - 0.15): beam((HP['legA'], b, 0.0), (HP['legA'], b, HP['h'][0]), 0.3, 'frame')
box(HP['a'][0] - 0.05, HP['a'][1] + 0.05, -HP['halfW'] + hn - 0.05, HP['halfW'] + 0.05, HP['h'][1] - hh0 - 0.12, HP['h'][1] - hh0 + 0.05, 'rim')
CV = C['conveyor']; s15 = math.radians(CV['slopeDeg']); th_ = math.radians(CV.get('dirDeg', 0.0)); ec = math.cos(th_) * t_h + math.sin(th_) * n_h; pc = np.cross(Z, ec)
camh = np.r_[(E - O)[:2] / np.linalg.norm((E - O)[:2]), 0.0]
if pc @ camh < 0: pc = -pc                                                                          # +w = the camera side (near rim of the bin)
base = O + n_h * CV['tailA']
Lc = lambda u, w, h: base + ec * u + pc * w + Z * h; hb = lambda u: CV['tailH'] + u * math.tan(s15)
U0, U1 = CV['startU'], CV['length']; cw = CV['chordW']
for w in (-CV['halfW'], CV['halfW']): beamP(Lc(U0, w, hb(U0)), Lc(U1, w, hb(U1)), cw, 'truss', pc)
uu = U0
while uu < U1 - 1e-6:                                                                                # belt deck + ore ridge
    u2 = min(uu + 1.5, U1); top0, top1 = hb(uu) + cw / 2, hb(u2) + cw / 2
    hexa([Lc(uu, -CV['halfW'], top0), Lc(u2, -CV['halfW'], top1), Lc(u2, CV['halfW'], top1), Lc(uu, CV['halfW'], top0), Lc(uu, -CV['halfW'], top0 + 0.15), Lc(u2, -CV['halfW'], top1 + 0.15), Lc(u2, CV['halfW'], top1 + 0.15), Lc(uu, CV['halfW'], top0 + 0.15)], 'belt')
    if uu >= 0.0: hexa([Lc(uu, -0.45, top0 + 0.15), Lc(u2, -0.45, top1 + 0.15), Lc(u2, 0.45, top1 + 0.15), Lc(uu, 0.45, top0 + 0.15), Lc(uu, -0.2, top0 + 0.5), Lc(u2, -0.2, top1 + 0.5), Lc(u2, 0.2, top1 + 0.5), Lc(uu, 0.2, top0 + 0.5)], 'ore')
    uu = u2
for k in range(0, int(U1 // 3) + 1):                                                                 # truss verticals / diagonals every 3 m
    u_ = min(k * 3.0, U1)
    for w in (-CV['halfW'], CV['halfW']): beamP(Lc(u_, w, hb(u_) - cw / 2), Lc(min(u_ + 1.5, U1), w, hb(min(u_ + 1.5, U1)) + cw / 2), 0.15, 'truss', pc)
# tail stand and mid A-frame (outer foot on EL 0; wall-side foot on a plinth levelled to the slope)
for w in (-CV['halfW'], CV['halfW']): beamP(Lc(U0 + 0.3, w, 0.0), Lc(U0 + 0.3, w, hb(U0 + 0.3)), 0.3, 'frame', pc)
AF = C['aFrame']; hA = hb(AF['u']); apex = Lc(AF['u'], 0.0, hA)
outer = Lc(AF['u'], AF['footHalf'], 0.0); inner = Lc(AF['u'], -AF['footHalf'], 0.0)
pl = PRM['plinth']; corners = [inner + ec * da + pc * db for da in (-pl['half'], pl['half']) for db in (-pl['half'], pl['half'])]
cz = [floor_z(p[0], p[1])[0] for p in corners]; usePlinth = max(cz) - O[2] > 0.15
if usePlinth:
    ztop = max(cz) + pl['proud']; zbot = min(cz) - pl['embed']
    hexa([np.r_[p[:2], zbot] for p in (corners[0], corners[2], corners[3], corners[1])] + [np.r_[p[:2], ztop] for p in (corners[0], corners[2], corners[3], corners[1])], 'plinth')
else: ztop = floor_z(*inner[:2])[0] - 0.03; zbot = ztop
zo = floor_z(*outer[:2])[0] - 0.03
beamP(np.r_[outer[:2], zo], apex, AF['legW'], 'frame', ec); beamP(np.r_[inner[:2], ztop], apex, AF['legW'], 'frame', ec)
beamP(Lc(AF['u'], -AF['footHalf'] * 0.5, hA * 0.5), Lc(AF['u'], AF['footHalf'] * 0.5, hA * 0.5), 0.3, 'frame', ec)
# belt head at point 5 and the receiving bin beyond it
HD = PRM['head']; uh = U1; hh = hb(uh) + HD['dropBelowBeltCentre']
head = Lc(uh, 0.0, hh); beamP(Lc(uh, -CV['halfW'] - 0.2, hh), Lc(uh, CV['halfW'] + 0.2, hh), HD['pulleyDia'], 'frame', ec)
if HD.get('style', 'v1') == 'v1':
    beamP(Lc(uh - 1.5, 0, hb(uh - 1.5)), Lc(uh + 0.6, 0, hh + 0.9), 0.5, 'frame', pc)              # v1 head hood
    LIP = Lc(uh + 0.4, 0, hh + 0.4)
else:                                                                                               # r2: short discharge lip below the pulley, then a clear gap
    la, ll, lw = math.radians(HD['lipDeg']), HD['lipLen'], HD['lipHalfW']; top = hh + HD['pulleyDia'] / 2 - 0.05
    p0 = lambda w: Lc(uh + 0.2, w, top); p1 = lambda w: Lc(uh + 0.2 + ll * math.cos(la), w, top - ll * math.sin(la))
    hexa([p0(-lw), p1(-lw), p1(lw), p0(lw), p0(-lw) + Z * 0.15, p1(-lw) + Z * 0.15, p1(lw) + Z * 0.15, p0(lw) + Z * 0.15], 'lip')
    for w in (-lw, lw): hexa([p0(w), p1(w), p1(w) + Z * 0.5, p0(w) + Z * 0.7, p0(w) + pc * 0.08 * np.sign(w), p1(w) + pc * 0.08 * np.sign(w), p1(w) + Z * 0.5 + pc * 0.08 * np.sign(w), p0(w) + Z * 0.7 + pc * 0.08 * np.sign(w)], 'lip')
    LIP = p1(0.0) + Z * 0.15
BN = PRM['bin']; bc_u, bc_w = uh + BN['centreAheadU'], BN['centreOutW']                            # bin centre in the conveyor frame
bu0, bu1, bw0, bw1 = bc_u - BN['halfU'], bc_u + BN['halfU'], bc_w - BN['halfW'], bc_w + BN['halfW']; zb0 = BN['floorEL']; t_ = BN['wallT']
binEL = lambda w: BN['backRimEL'] + (BN['nearRimEL'] - BN['backRimEL']) * (w - bw0) / (bw1 - bw0)  # near rim on the outer (+w, camera) side
hexa([Lc(bu0, bw0, zb0), Lc(bu1, bw0, zb0), Lc(bu1, bw1, zb0), Lc(bu0, bw1, zb0), Lc(bu0, bw0, zb0 + 0.2), Lc(bu1, bw0, zb0 + 0.2), Lc(bu1, bw1, zb0 + 0.2), Lc(bu0, bw1, zb0 + 0.2)], 'binWall')
hexa([Lc(bu0, bw0, zb0), Lc(bu1, bw0, zb0), Lc(bu1, bw0 + t_, zb0), Lc(bu0, bw0 + t_, zb0), Lc(bu0, bw0, BN['backRimEL']), Lc(bu1, bw0, BN['backRimEL']), Lc(bu1, bw0 + t_, BN['backRimEL']), Lc(bu0, bw0 + t_, BN['backRimEL'])], 'binWall')
hexa([Lc(bu0, bw1 - t_, zb0), Lc(bu1, bw1 - t_, zb0), Lc(bu1, bw1, zb0), Lc(bu0, bw1, zb0), Lc(bu0, bw1 - t_, BN['nearRimEL']), Lc(bu1, bw1 - t_, BN['nearRimEL']), Lc(bu1, bw1, BN['nearRimEL']), Lc(bu0, bw1, BN['nearRimEL'])], 'binWall')
for (ua, ub) in ((bu0, bu0 + t_), (bu1 - t_, bu1)):
    hexa([Lc(ua, bw0, zb0), Lc(ub, bw0, zb0), Lc(ub, bw1, zb0), Lc(ua, bw1, zb0), Lc(ua, bw0, binEL(bw0)), Lc(ub, bw0, binEL(bw0)), Lc(ub, bw1, binEL(bw1)), Lc(ua, bw1, binEL(bw1))], 'binWall')
hexa([Lc(bu0 - 0.05, bw1 - t_ - 0.05, BN['nearRimEL']), Lc(bu1 + 0.05, bw1 - t_ - 0.05, BN['nearRimEL']), Lc(bu1 + 0.05, bw1 + 0.05, BN['nearRimEL']), Lc(bu0 - 0.05, bw1 + 0.05, BN['nearRimEL']),
      Lc(bu0 - 0.05, bw1 - t_ - 0.05, BN['nearRimEL'] + 0.15), Lc(bu1 + 0.05, bw1 - t_ - 0.05, BN['nearRimEL'] + 0.15), Lc(bu1 + 0.05, bw1 + 0.05, BN['nearRimEL'] + 0.15), Lc(bu0 - 0.05, bw1 + 0.05, BN['nearRimEL'] + 0.15)], 'rim')
legs = [(bu0 + 0.3, bw0 + 0.3), (bu1 - 0.3, bw0 + 0.3), (bu0 + 0.3, bw1 - 0.3), (bu1 - 0.3, bw1 - 0.3)]; legz = []
for (lu, lw) in legs:
    p = Lc(lu, lw, 0.0); z, part = floor_z(p[0], p[1]); legz.append((p, z, part)); beamP(np.r_[p[:2], z - 0.03], Lc(lu, lw, zb0), 0.35, 'frame', ec)
# ore: heap in the bin (crest under the trajectory), stream from the head, a few lumps falling from the drum into the low hopper
cx_u = uh + BN['impactAheadU']; crest = Lc(cx_u, 0.0, BN['heapCrestEL'])
for k in range(10):
    for j in range(10):
        u_ = bu0 + t_ + (bu1 - bu0 - 2 * t_) * (k + 0.5) / 10; w_ = bw0 + t_ + (bw1 - bw0 - 2 * t_) * (j + 0.5) / 10; p = Lc(u_, w_, 0)
        hgt = max(zb0 + 0.3, BN['heapCrestEL'] - 0.7 * math.hypot(u_ - cx_u, w_)); lump(Lc(u_, w_, hgt - 0.15), 0.32, 'ore')
v0 = HD.get('v0', 2.5); SPTS = []
for k in range(40):                                                                                # discharge curtain from the lip edge, 0.8 m wide
    tt = 0.02 + k * 0.02; du = v0 * tt; dz = -0.5 * 9.81 * tt * tt; pcen = LIP + ec * du + Z * dz
    if pcen[2] - O[2] < BN['heapCrestEL'] - 0.2: break
    SPTS.append(pcen)
    if k % 2 == 0:
        for w_ in (-0.25, 0.25): lump(pcen + pc * (w_ + rng.uniform(-0.08, 0.08)), 0.36, 'stream')
for k in range(4): lump(L(ac - 0.2 + rng.uniform(-0.3, 0.3), rng.uniform(-0.6, 0.6), hc - R - 0.3 - k * 0.35), 0.25, 'ore')
NEW = np.array(TR); GRP = np.array(G); GN = sorted(set(G))
# ---- checks
ovl = {}
for i, j in mk(NEW).overlap(BS): k = '%s x %s' % (GRP[i], pid[j]); ovl[k] = ovl.get(k, 0) + 1
TA = np.concatenate([T, NEW]); BA = mk(TA); nT = len(T)
pts = np.array([proj(p)[0] for p in NEW.reshape(-1, 3)]); x0, y0 = np.floor(pts.min(0)).astype(int) - 3; x1, y1 = np.ceil(pts.max(0)).astype(int) + 3
# installed occluders in front of the receiving end: rays to bin / stream sample points
recv = NEW[np.isin(GRP, ['binWall', 'rim'])].reshape(-1, 3); blocked = {}
for p in recv[::3]:
    dd = p - E; Ld = np.linalg.norm(dd); h = BS.ray_cast(ev, Vector(dd / Ld), Ld - 0.05)
    if h[0] is not None: k = str(pid[h[2]]); blocked[k] = blocked.get(k, 0) + 1
# visible fall: head discharge point -> where the line of sight over the near rim top meets the stream (screen px)
qh = proj(Lc(uh + 0.4, 0, hh - HD['pulleyDia'] / 2))[0]; im_pt = SPTS[-1] if SPTS else Lc(cx_u, 0.0, BN['heapCrestEL'])
rimc = Lc(cx_u, bw1, BN['nearRimEL'] + 0.15); qr = proj(rimc)[0]; qi = proj(im_pt)[0]; qtop = proj(Lc(cx_u, 0.0, hh))[0]
fall = {'headDischargePx': qh.round(1).tolist(), 'nearRimTopPx': qr.round(1).tolist(), 'impactPx': qi.round(1).tolist(),
        'fullFallPx': round(float(qi[1] - qh[1]), 1), 'visibleFallPx': round(float(min(qr[1], qi[1]) - qh[1]), 1), 'fallM': round(hh - HD['pulleyDia'] / 2 - BN['heapCrestEL'], 2)}
GI = {str(g): np.flatnonzero(GRP == g) + nT for g in set(GRP)}
def first(p, tol):
    dd = p - E; Ld = np.linalg.norm(dd); h = BA.ray_cast(ev, Vector(dd / Ld), Ld + 1.0)
    if h[0] is None: return 'none', False
    k = h[2]; g = str(pid[k]) if k < nT else 'new:' + str(GRP[k - nT]); return g, bool(np.linalg.norm(np.array(h[0]) - p) <= tol)
# drum outer rim on the camera-facing end disc, and the bite curve where the tooth-tip cylinder meets the face
camT = float((E - O)[:2] @ t_h[:2]); bcam = -W / 2 if camT < 0 else W / 2
RR = R - D['toothM'] - 0.05                                                                         # the drum's outer circle (core rim, inside every tooth gap)
rim = [L(ac + RR * math.cos(2 * math.pi * k / 72), bcam, hc + RR * math.sin(2 * math.pi * k / 72)) for k in range(72)]
rv = [first(p, 0.3) for p in rim]; occ = {}
for (g, ok) in rv:
    if not ok: occ[g] = occ.get(g, 0) + 1
vis_idx = [k for k, (g, ok) in enumerate(rv) if ok]; rq = [proj(rim[k])[0] for k in range(72)]
rimLenPx = sum(np.linalg.norm(rq[k] - rq[(k + 1) % 72]) for k in range(72) if rv[k][1] and rv[(k + 1) % 72][1])
runs = []; cur = []
for k in range(144):
    if rv[k % 72][1]: cur.append(k % 72)
    elif cur: runs.append(cur); cur = []
longest = max(runs, key=len) if runs else []
# silhouette: just outside the tooth-tip circle (R + 0.5 on the same disc plane) -> what is behind: rock (edge reads against the face / floor) or
# another equipment part (outline merges); only angles whose rim point itself is visible count
outer_ = [L(ac + (R + 0.5) * math.cos(2 * math.pi * k / 72), bcam, hc + (R + 0.5) * math.sin(2 * math.pi * k / 72)) for k in range(72)]
og = [first(p, 0.6)[0] for p in outer_]
edgeRock = [k for k in range(72) if rv[k][1] and not og[k].startswith('new:')]; edgeMerge = {}
for k in range(72):
    if rv[k][1] and og[k].startswith('new:'): edgeMerge[og[k]] = edgeMerge.get(og[k], 0) + 1
bite = []
for hh_ in np.linspace(hc - R * 0.95, hc + R * 0.95, 40):                                          # where the tip circle crosses the face line a = aface(h)
    da = aface(hh_) - ac; dh = hh_ - hc
    if abs(math.hypot(da, dh) - R) < 0.06:
        for bb in np.linspace(-W / 2, W / 2, 7): bite.append(L(aface(hh_), bb, hh_))
if not bite:
    for th in np.linspace(0, 2 * math.pi, 720, endpoint=False):
        pa, ph_ = ac + R * math.cos(th), hc + R * math.sin(th)
        if abs(pa - aface(ph_)) < 0.02:
            for bb in np.linspace(-W / 2, W / 2, 7): bite.append(L(pa, bb, ph_))
bv = [first(p, 0.3) for p in bite]; biteOcc = {}
for (g, ok) in bv:
    if not ok: biteOcc[g] = biteOcc.get(g, 0) + 1
camBite = [k for k, p in enumerate(bite) if abs(((p - O) @ t_h) - bcam) < 0.05]
sv = [(g, g == 'new:stream') for (g, ok) in (first(p, 0.45) for p in SPTS)]; svis = [proj(p)[0] for p, (g, ok) in zip(SPTS, sv) if ok]
streamVis = {'samples': len(SPTS), 'visible': len(svis), 'visibleTopPx': [round(float(v), 1) for v in min(svis, key=lambda q: q[1])] if svis else None,
             'visibleBottomPx': [round(float(v), 1) for v in max(svis, key=lambda q: q[1])] if svis else None,
             'visibleHeightPx': round(float(max(q[1] for q in svis) - min(q[1] for q in svis)), 1) if svis else 0.0,
             'occluders': {g: sum(1 for (gg, ok) in sv if gg == g and not ok) for g in set(gg for gg, ok in sv)}}
lipq = proj(LIP)[0]; impq = proj(im_pt)[0]; nr = proj(Lc((bu0 + bu1) / 2, bw1, BN['nearRimEL'] + 0.15))[0]; br = proj(Lc((bu0 + bu1) / 2, bw0, BN['backRimEL']))[0]
inMouth = (bu0 + t_ <= (im_pt - base) @ ec <= bu1 - t_) and (bw0 + t_ <= (im_pt - base) @ pc <= bw1 - t_)
eruns = []; cur = []
for k in range(144):
    if (k % 72) in edgeRock: cur.append(k % 72)
    elif cur: eruns.append(cur); cur = []
elong = max(eruns, key=len) if eruns else []
ends = {'drumRim': {'cameraEnd_b': bcam, 'visibleArcDeg': len(vis_idx) * 5, 'longestRunDeg': len(longest) * 5, 'visibleRimPx': round(float(rimLenPx), 1), 'occluders': occ,
                    'edgeAgainstRockDeg': len(edgeRock) * 5, 'edgeAgainstRockLongestDeg': min(360, len(elong) * 5), 'edgeAgainstRockLongestAnglesDeg': [elong[0] * 5, elong[-1] * 5] if elong else None,
                    'edgeMergesWith': edgeMerge, 'edgeAgainstRockPx': round(float(sum(np.linalg.norm(rq[k] - rq[(k + 1) % 72]) for k in edgeRock if (k + 1) % 72 in edgeRock)), 1),
                    'visibleRimScreenPts': [rq[k].round(1).tolist() for k in vis_idx]},
        'bite': {'samples': len(bite), 'visible': int(sum(ok for g, ok in bv)), 'cameraEndVisible': int(sum(bv[k][1] for k in camBite)), 'cameraEndSamples': len(camBite), 'occluders': biteOcc,
                 'screenPx': [proj(p)[0].round(1).tolist() for p, (g, ok) in zip(bite, bv) if ok][:12]},
        'discharge': {'lipEdgePx': lipq.round(1).tolist(), 'impactPx': impq.round(1).tolist(), 'nearRimTopPx': nr.round(1).tolist(), 'backRimTopPx': br.round(1).tolist(), 'impactInsideMouth': bool(inMouth),
                      'nearRimBelowImpactPx': round(float(nr[1] - impq[1]), 1), 'gapLipToNearRimPx': round(float(nr[1] - lipq[1]), 1), 'stream': streamVis}}
# ---- light fit on the frame's rock00 pixels near the site
import bpy
img = bpy.data.images.load(PH); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
LIN = lin(px); Lw = np.array([0.2126, 0.7152, 0.0722])
rows = []
for yy in range(100, 270, 2):
    for xx in range(680, 1100, 2):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = BS.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is None or pid[h[2]] != 'foundation574/rock00': continue
        n = np.cross(T[h[2]][1] - T[h[2]][0], T[h[2]][2] - T[h[2]][0]); n /= np.linalg.norm(n); n = n if n @ d < 0 else -n; rows.append((n, LIN[yy, xx]))
Nn = np.array([r[0] for r in rows]); Cc = np.array([r[1] for r in rows]); Lv = Cc @ Lw
WN = np.r_[n_h, 0.0][:3]                                                                            # the wall normal: the frame's lit vertical rock faces the camera
wallC = (Nn @ WN) > 0.9; floorC = Nn[:, 2] > 0.9; Lwall = float(np.median(Lv[wallC])); Lfloor = float(np.median(Lv[floorC])); Lamb = 0.6 * min(Lwall, Lfloor)
co = np.array([Lamb, Lfloor, Lwall]); SL = WN; rockChroma = Cc.mean(0) / Lv.mean()
pred = np.array([max(0.0, 1 - max(0, n[2]) - max(0, n @ WN)) * Lamb + max(0, n[2]) * Lfloor + max(0, n @ WN) * Lwall for n in Nn]); r2 = 1 - ((pred - Lv) ** 2).sum() / ((Lv - Lv.mean()) ** 2).sum()
ALB = PRM['albedo']; CHR = {k: np.array(v) if v != 'rock' else rockChroma for k, v in PRM['chroma'].items()}
def shade(n, g):
    up, wl = max(0.0, float(n[2])), max(0.0, float(n @ WN)); return (max(0.0, 1 - up - wl) * Lamb + up * Lfloor + wl * Lwall) * ALB[g] * CHR[g if g in CHR else 'default']
NA = np.cross(NEW[:, 1] - NEW[:, 0], NEW[:, 2] - NEW[:, 0]); NA /= np.linalg.norm(NA, axis=1)[:, None]
OUTL = LIN.copy(); vis = {}; SS = 4; GN2 = sorted(set(str(g) for g in GRP)); IDM = -np.ones((720, 1280), int)
for yy in range(max(0, y0), min(720, y1)):
    for xx in range(max(0, x0), min(1280, x1)):
        acc = np.zeros(3); hit = 0; cnt = {}
        for sy in range(SS):
            for sx in range(SS):
                d = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d); h = BA.ray_cast(ev, Vector(d), 3000.0)
                if h[0] is None or h[2] < nT: acc += LIN[yy, xx]; continue
                k = h[2] - nT; n = NA[k] if NA[k] @ d < 0 else -NA[k]; acc += shade(n, str(GRP[k])); hit += 1; g_ = str(GRP[k]); vis[g_] = vis.get(g_, 0) + 1; cnt[g_] = cnt.get(g_, 0) + 1
        if hit: OUTL[yy, xx] = acc / SS ** 2
        if hit >= SS * SS // 2: IDM[yy, xx] = GN2.index(max(cnt, key=cnt.get))
after = np.clip(srgb(OUTL), 0, 1)
# screen-space outline check at native size: drum (+hub) pixel edges against the photo (rock) vs against other equipment; stream / lip pixels
LUM = (np.round(after * 255) @ np.array([0.2126, 0.7152, 0.0722]))
dset = [GN2.index(g) for g in ('drum', 'hub') if g in GN2]; isD = np.isin(IDM, dset); rockEdge = 0; rockEdgeContrast = 0; merge = {}; dC = []
for yy, xx in zip(*np.nonzero(isD)):
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        y2, x2 = yy + dy, xx + dx
        if isD[y2, x2]: continue
        if IDM[y2, x2] < 0:
            rockEdge += 1; c = abs(LUM[yy, xx] - LUM[y2, x2]); dC.append(c); rockEdgeContrast += int(c >= 6)
        else: g_ = GN2[IDM[y2, x2]]; merge[g_] = merge.get(g_, 0) + 1
biteNear = 0
for p in [np.array(q) for q in ends['bite']['screenPx']]:
    x_, y_ = int(round(p[0])), int(round(p[1]))
    win_ = isD[y_ - 2:y_ + 3, x_ - 2:x_ + 3]; biteNear += int(win_.any() and (IDM[y_ - 2:y_ + 3, x_ - 2:x_ + 3] < 0).any())
sIdx = GN2.index('stream') if 'stream' in GN2 else -9; ys_, xs_ = np.nonzero(IDM == sIdx)
lIdx = [GN2.index(g) for g in ('lip',) if g in GN2]; ly_, lx_ = np.nonzero(np.isin(IDM, lIdx)) if lIdx else (np.array([]), np.array([]))
screenCheck = {'drumPx': int(isD.sum()), 'drumEdgesToPhoto': rockEdge, 'drumEdgesToPhotoContrast>=6': rockEdgeContrast, 'drumEdgeContrastMedian': round(float(np.median(dC)), 1) if dC else None, 'drumEdgesMergeWith': merge,
               'bitePointsWithDrumAndRockWithin2px': biteNear, 'streamPx': int(len(ys_)), 'streamScreenY': [int(ys_.min()), int(ys_.max())] if len(ys_) else None, 'streamHeightPx': int(ys_.max() - ys_.min() + 1) if len(ys_) else 0,
               'lipPx': int(len(ly_)), 'lipBottomY': int(ly_.max()) if len(ly_) else None}
ends['screenCheck'] = screenCheck; np.save(os.path.join(OUT, 'idm.npy'), IDM); json.dump(GN2, open(os.path.join(OUT, 'idm_groups.json'), 'w'))
im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([after[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = os.path.join(OUT, 'composite-720.png'); im.file_format = 'PNG'; im.save()
fmt = lambda p: [round(float(v), 3) for v in p]
rep = {'ends': ends, 'station': STATION, 'bitePoint': fmt(L(aface(hc), 0, hc)), 'drumCentre': fmt(L(ac, 0, hc)), 'drumPx': proj(L(ac, 0, hc))[0].round(1).tolist(), 'lowEndReceiving': fmt(Lc(0.0, 0.0, hb(0.0) + cw / 2 + 0.15)),
       'mainFramePortalFeet': [fmt(L(MF['a'], b + mb, 0.0)) for b in (-MF['halfSpan'], MF['halfSpan'])], 'mainFrameFeetFloorZ': [round(floor_z(*L(MF['a'], b + mb, 0.0)[:2])[0], 3) for b in (-MF['halfSpan'], MF['halfSpan'])],
       'hopperLegs': [fmt(L(HP['legA'], b, 0.0)) for b in (-HP['halfW'] + hn + 0.15, HP['halfW'] - 0.15)], 'hopperLegsFloorZ': [round(floor_z(*L(HP['legA'], b, 0.0)[:2])[0], 3) for b in (-HP['halfW'] + hn + 0.15, HP['halfW'] - 0.15)],
       'boom': {'fromDrumAxis': fmt(L(ac, bb0, hc)), 'toPortalTop': fmt(L(btop[0], btop[1], btop[2]))}, 'dischargeLipEdge': fmt(LIP),
       'tailStandFloorZ': [round(floor_z(*Lc(U0 + 0.3, w, 0.0)[:2])[0], 3) for w in (-CV['halfW'], CV['halfW'])], 'beltEnd': fmt(Lc(U1, 0, hb(U1))), 'head': {'pulleyCentre': fmt(head), 'dischargeLip': fmt(Lc(uh + 0.4, 0, hh + 0.4)), 'px': proj(head)[0].round(1).tolist()},
       'bin': {'centreFloorPlan': fmt(Lc(bc_u, bc_w, 0)), 'mouthCentre': fmt(Lc(bc_u, bc_w, (BN['backRimEL'] + BN['nearRimEL']) / 2)), 'sizeM': [2 * BN['halfU'], 2 * BN['halfW']],
               'backRimZ': round(float(O[2] + BN['backRimEL']), 3), 'nearRimZ': round(float(O[2] + BN['nearRimEL']), 3), 'floorZ': round(float(O[2] + zb0), 3), 'impactPoint': fmt(im_pt),
               'fallDirection': 'forward along the belt (direction %s), dropping %.2f m from the head lip to the heap crest' % (fmt(ec), fall['fallM']), 'px': proj(Lc(bc_u, bc_w, BN['nearRimEL']))[0].round(1).tolist()},
       'binLegs': [{'siteM': fmt(np.r_[p[:2], O[2]]), 'floorZ': round(z, 3), 'floorPart': part, 'deltaM': round(z - O[2], 3), 'legLengthM': round(float(O[2] + zb0 - z), 3)} for (p, z, part) in legz],
       'aFrame': {'apex': fmt(apex), 'outerFoot': fmt(np.r_[outer[:2], zo + 0.03]), 'innerFoot': fmt(np.r_[inner[:2], ztop + (0.0 if usePlinth else 0.03)]), 'footprintFloorZ': [round(z, 3) for z in cz],
                  'plinth': bool(usePlinth), 'plinthTopZ': round(ztop, 3) if usePlinth else None, 'innerFootVsEL0M': round(float(max(cz) - O[2]), 3)},
       'visibleFall': fall, 'installedBlockingReceivingEnd': blocked, 'overlapsWithInstalled': ovl, 'visibleSubsamples': vis, 'lightFit': {'model': 'empirical blend of the frame rock00 luminance: wall-facing (n . wallNormal) -> wall median, up-facing -> floor median, rest -> 0.6 x the darker', 'r2': round(float(r2), 3), 'ambient_floor_wall': co.round(5).tolist(), 'rockPx': len(rows), 'rockChroma': rockChroma.round(3).tolist()},
       'window': [int(x0), int(y0), int(x1), int(y1)], 'tris': int(len(NEW))}
np.savez_compressed(os.path.join(OUT, 'mesh.npz'), NEW=NEW, GRP=GRP)
json.dump(rep, open(os.path.join(OUT, 'compose.json'), 'w'), indent=1, ensure_ascii=False); print('COMPOSE_OK', json.dumps(rep, ensure_ascii=False))
