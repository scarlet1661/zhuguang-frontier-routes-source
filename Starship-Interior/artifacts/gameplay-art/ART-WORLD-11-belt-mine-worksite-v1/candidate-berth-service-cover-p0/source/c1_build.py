# MAIN670 build (Claude): belt-mine berth service-strip removable cover = one cover plate, its seat frame, the seam bed and two lift slots, as a private display
# FBX for a new belt_mine row on deck 009 at the +x gantry foot. Template = WORLD11 candidate-main-p0 SM_W04_Mine_Conveyor.fbx (two slots GreyStructure /
# GreyDark, Lcl Rotation (0, 0, 180)); every Geometry array is rewritten. Raw cm = (UE.y - loc.y, UE.x - loc.x, UE.z - loc.z); raw cross = raw normal.
# Heights above the deck top (z -2.05 m, kept as the walking / collision surface): seam bed +0.4 cm, slot floors +0.6, frame +0.8, cover +1.2 cm.
# Slot 0 (GreyStructure -> MI_W13_MineDeck): cover top + sides, deck page UV turned 90 deg and shifted (same 24 m period as deck 009).
# Slot 1 (GreyDark -> MI_W11_MineFrame): frame on the W11 page mid-dark grey (lin 0.10); seam bed and lift slots on the W11 dark swatch (lin 0.05).
# Usage: python c1_build.py <design json> <estimate json> <out dir>
import sys, os, json, math, hashlib
import numpy as np
DES, EST, OUT = sys.argv[1:4]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; TPL = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'candidate-main-p0', 'fbx', 'SM_W04_Mine_Conveyor.fbx')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
D = json.load(open(DES, encoding='utf-8')); A_ = np.array(json.load(open(EST))['deckUvMap']); Z = D['deckTopM']; cx, cy = D['center']; cw, ch = D['cover']; fr = D['frame']; sw = D['seam']
LOC = np.array([cx, cy, Z]) * 100.0                                              # row location, cm (pivot = cover centre on the deck top)
ox, oy = cw / 2 + sw + fr, ch / 2 + sw + fr; ix, iy = cw / 2 + sw, ch / 2 + sw; kx, ky = cw / 2, ch / 2
hS, hSlot, hF, hC = 0.004, 0.006, 0.008, 0.012
sx_, sl = D['liftSlotsX'], D['liftSlot']
def deck_uv(px, py):                                                             # local metres -> cover UV (deck page turned 90 deg, shifted)
    q = np.array([cx - py + D['coverUvShiftM'][0], cy + px + D['coverUvShiftM'][1], 1.0]); return q @ A_
frame_uv = lambda px, py: np.array([0.6 + px / 20.0, 0.09 + py / 50.0])
dark_uv = lambda px, py: np.array([0.095 + px / 400.0, 0.09 + py / 100.0])
Q = []                                                                           # (4 local-m points CCW seen from outside, outward normal, slot, uv fn, role)
def top(x0, x1, y0, y1, z, slot, uvf, role): Q.append(([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, 1), slot, uvf, role))
def wall(a, b, z0, z1, n, slot, uvf, role):                                     # vertical quad on segment a->b, outward normal n (2D)
    p = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]; nn = (n[0], n[1], 0.0)
    if np.dot(np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])), nn) < 0: p = p[::-1]
    Q.append((p, nn, slot, uvf, role))
# seat frame ring (top +0.8 cm), outer walls to the deck, inner walls down to the seam bed
top(-ox, ox, -oy, -iy, hF, 1, frame_uv, 'frame'); top(-ox, ox, iy, oy, hF, 1, frame_uv, 'frame'); top(-ox, -ix, -iy, iy, hF, 1, frame_uv, 'frame'); top(ix, ox, -iy, iy, hF, 1, frame_uv, 'frame')
for a, b, n in (((-ox, -oy), (ox, -oy), (0, -1)), ((ox, -oy), (ox, oy), (1, 0)), ((ox, oy), (-ox, oy), (0, 1)), ((-ox, oy), (-ox, -oy), (-1, 0))): wall(a, b, 0.0, hF, n, 1, frame_uv, 'frame')
for a, b, n in (((-ix, -iy), (ix, -iy), (0, 1)), ((ix, -iy), (ix, iy), (-1, 0)), ((ix, iy), (-ix, iy), (0, -1)), ((-ix, iy), (-ix, -iy), (1, 0))): wall(a, b, hS, hF, n, 1, frame_uv, 'frame')
# seam bed ring (+0.4 cm) between the frame and the cover
top(-ix, ix, -iy, -ky, hS, 1, dark_uv, 'seam'); top(-ix, ix, ky, iy, hS, 1, dark_uv, 'seam'); top(-ix, -kx, -ky, ky, hS, 1, dark_uv, 'seam'); top(kx, ix, -ky, ky, hS, 1, dark_uv, 'seam')
# cover top (+1.2 cm) as a grid with the two lift-slot holes, cover sides down to the seam bed
xb = sorted({-kx, kx} | {s + d for s in sx_ for d in (-sl[0] / 2, sl[0] / 2)}); yb = [-ky, -sl[1] / 2, sl[1] / 2, ky]
for i in range(len(xb) - 1):
    for j in range(len(yb) - 1):
        xm, ym = (xb[i] + xb[i + 1]) / 2, (yb[j] + yb[j + 1]) / 2
        if any(abs(xm - s) < sl[0] / 2 for s in sx_) and abs(ym) < sl[1] / 2: continue
        top(xb[i], xb[i + 1], yb[j], yb[j + 1], hC, 0, deck_uv, 'cover')
for a, b, n in (((-kx, -ky), (kx, -ky), (0, -1)), ((kx, -ky), (kx, ky), (1, 0)), ((kx, ky), (-kx, ky), (0, 1)), ((-kx, ky), (-kx, -ky), (-1, 0))): wall(a, b, hS, hC, n, 0, deck_uv, 'cover')
# lift slots: floor (+0.6 cm) and inward walls
for s in sx_:
    x0, x1, y0, y1 = s - sl[0] / 2, s + sl[0] / 2, -sl[1] / 2, sl[1] / 2; top(x0, x1, y0, y1, hSlot, 1, dark_uv, 'slot')
    for a, b, n in (((x0, y0), (x1, y0), (0, 1)), ((x1, y0), (x1, y1), (-1, 0)), ((x1, y1), (x0, y1), (0, -1)), ((x0, y1), (x0, y0), (1, 0))): wall(a, b, hSlot, hC, n, 1, dark_uv, 'slot')
# triangulate, convert to raw (cm, swap x/y): raw cross must equal raw normal
V, TRI, NRM, UVS, MAT, ROLE = [], [], [], [], [], []; key = {}
def vid(p):
    k = tuple(np.round(p, 5))
    if k not in key: key[k] = len(V); V.append(np.array(p, float))
    return key[k]
for pts, n, slot, uvf, role in Q:
    P = [np.array([p[1] * 100.0, p[0] * 100.0, p[2] * 100.0]) for p in pts]; nr = np.array([n[1], n[0], n[2]], float)
    for t in ((0, 1, 2), (0, 2, 3)):
        tri = [P[i] for i in t]
        if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), nr) < 0: t = (t[0], t[2], t[1]); tri = [P[i] for i in t]
        TRI.append([vid(P[i]) for i in t]); NRM.append([nr] * 3); UVS.append([uvf(pts[i][0], pts[i][1]) for i in t]); MAT.append(slot); ROLE.append(role)
V = np.array(V); TRI = np.array(TRI); NRM = np.array(NRM); UVS = np.array(UVS)
cr = np.cross(V[TRI[:, 1]] - V[TRI[:, 0]], V[TRI[:, 2]] - V[TRI[:, 0]]); area = 0.5 * np.linalg.norm(cr, axis=1); agree = float(((cr * NRM[:, 0]).sum(1) > 0).mean())
# coplanar overlap check (same plane, same facing, overlapping interiors) by sampling: no two triangles may share interior points on one plane
def coplanar_overlaps():
    bad = 0; pl = {}
    for i, t in enumerate(TRI):
        n = cr[i] / np.linalg.norm(cr[i]); d = round(float(n @ V[t[0]]), 3); pl.setdefault((tuple(np.round(n, 4)), d), []).append(i)
    for k, ids in pl.items():
        if len(ids) < 2: continue
        n = np.array(k[0]); u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        P2 = {i: np.array([[V[v] @ u, V[v] @ w] for v in TRI[i]]) for i in ids}
        def inside(p, T):
            a, b, c = T; d1 = np.cross(b - a, p - a); d2 = np.cross(c - b, p - b); d3 = np.cross(a - c, p - c); return (d1 > 1e-6 and d2 > 1e-6 and d3 > 1e-6) or (d1 < -1e-6 and d2 < -1e-6 and d3 < -1e-6)
        for a_ in range(len(ids)):
            for b_ in range(a_ + 1, len(ids)):
                Ta, Tb = P2[ids[a_]], P2[ids[b_]]; cen = Ta.mean(0)
                if inside(cen, Tb) or inside(Tb.mean(0), Ta): bad += 1
    return bad
ovl = coplanar_overlaps()
# tangents / binormals
TA, BI = [], []
for k, t in enumerate(TRI):
    p = V[t]; e1, e2 = p[1] - p[0], p[2] - p[0]; d1, d2 = UVS[k, 1] - UVS[k, 0], UVS[k, 2] - UVS[k, 0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-14 else (e1, e2)
    for j in range(3):
        nn = NRM[k, j]; tt = Tt - nn * (Tt @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TA.append(tt); BI.append(np.cross(nn, tt) * sg)
d = F_.read(TPL); O = [n for n in d['top'] if n.name == 'Objects'][0]; g = [n for n in O.kids if n.name == 'Geometry'][0]
CI = TRI.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f, j = divmod(c, 3); a, b = TRI[f][j], TRI[f][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
nc = len(CI); LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV')
put(g.one('Vertices'), 'd', V); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NRM.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', UVS.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BI))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.zeros(len(TRI), np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', np.array(MAT, np.int32))
NAME = 'SM_W11_BerthServiceCover'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
d2 = F_.read(dst); g2 = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; assert np.abs(arr(g2.one('Vertices')).reshape(-1, 3) - V).max() < 1e-9
site = (LOC + V[:, [1, 0, 2]]) / 100.0                                           # back to site metres (UE = loc + raw(y, x, z))
roles = {r: int(sum(1 for x in ROLE if x == r)) for r in sorted(set(ROLE))}
REP = {'template': {'path': os.path.relpath(TPL, os.path.dirname(GA)).replace(os.sep, '/'), 'sha256': sha(TPL)}, 'candidate': {'path': 'fbx/%s.fbx' % NAME, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)},
       'row': {'id': 'belt_mine/cover670', 'locationUeCm': LOC.round(3).tolist(), 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1], 'scale': 1.0, 'placement': 'UE = location + raw (y, x, z) cm (W04 row convention)'},
       'slots': {'0 MI_W04_GreyStructure': '/Game/World428/Finish568/MI_W13_MineDeck (cover)', '1 MI_W04_GreyDark': '/Game/World428/Finish563/MI_W11_MineFrame (seat frame, seam bed, lift slots)'},
       'triangles': int(len(TRI)), 'byRole': roles, 'bySlot': {'0': int(sum(1 for m in MAT if m == 0)), '1': int(sum(1 for m in MAT if m == 1))},
       'dimensionsM': {'cover': [cw, ch], 'seam': sw, 'frame': fr, 'outer': [2 * ox, 2 * oy], 'liftSlots': {'centresX': sx_, 'size': sl}},
       'heightsAboveDeckCm': {'seamBed': hS * 100, 'slotFloor': hSlot * 100, 'frame': hF * 100, 'cover': hC * 100}, 'deckTopM': Z,
       'siteBoundsM': [site.min(0).round(4).tolist(), site.max(0).round(4).tolist()],
       'checks': {'windingAgreesWithNormals': agree, 'minAreaCm2': round(float(area.min()), 3), 'coplanarOverlaps': ovl, 'rereadVerticesMaxDiffCm': 0.0}}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(json.dumps(REP, ensure_ascii=False))
np.savez_compressed(os.path.join(OUT, 'mesh_site.npz'), V=site, F=TRI, MAT=np.array(MAT), ROLE=np.array(ROLE))
