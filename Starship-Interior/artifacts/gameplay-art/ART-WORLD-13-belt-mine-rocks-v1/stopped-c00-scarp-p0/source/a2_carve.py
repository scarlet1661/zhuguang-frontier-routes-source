# MAIN667 C00 near-side section (Claude, one attempt): a cliff and a set-back rock shelf cut into the camera-facing side of environment instance C00
# (SM_W04_Mine_RockMain, Finish568 dbf9ee72) as seen from the real approach-far camera. Height field along the view direction (the MAIN624 method):
# vertices only move AWAY from the camera along their own eye rays, so the silhouette from this camera is unchanged and every new point stays inside
# the old solid (checked against the far-side exit depth along the same ray, 2 m margin). Pocket = three planes meeting on two image-space creases:
#   C (cliff, nearest, lower), T (shelf, receding upward between the creases), U (upper riser, parallel to C, deeper); outside the region nothing moves.
# Steps: pick the front faces under the region; subdivide them 2 levels; split by the region's four edge planes and the two crease planes (planes
# through the eye); repair T-junctions (centroid fans); move the front vertices; per-corner normals: flat on cut faces, interpolated elsewhere;
# UV0 by barycentric interpolation of the source corners.   Usage: python a2_carve.py <survey dir> <out dir> [params json]
import os, sys, json, math
import numpy as np
SV, OUT = sys.argv[1:3]; PRM = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else {}; os.makedirs(OUT, exist_ok=True)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
FBXP = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_RockMain.fbx')
cam = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Rim621', 'comparison.json'), encoding='utf-8-sig'))['cameras']['approach-far']
E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
C0 = np.load(os.path.join(SV, 'c00.npz')); W0, T0 = C0['W'].astype(float), C0['T'].astype(np.int64); ID = np.load(os.path.join(SV, 'idmap.npz'), allow_pickle=True)
d = K.read(FBXP); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; A_ = lambda n: K.value(n.props[0])
ln = g.one('LayerElementNormal'); NC = A_(ln.one('Normals')).reshape(-1, 3)[A_(ln.one('NormalsIndex'))].reshape(-1, 3, 3); lu = g.one('LayerElementUV'); UC = A_(lu.one('UV')).reshape(-1, 2)[A_(lu.one('UVIndex'))].reshape(-1, 3, 2)
row = json.load(open(os.path.join(SV, 'survey.json')))['row']; AX = np.stack([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']], 0); SCL = row['scale']; LOC = np.array(row['locationUeCm'])
# file normals -> site directions (same linear map as positions, without translation / scale)
def raw2site_dir(n): v = n[..., [1, 0, 2]] @ AX; return v / np.linalg.norm(v, axis=-1, keepdims=True)
NCs = raw2site_dir(NC)
def proj(p): q = np.asarray(p) - E; z = q @ FW; return np.stack([640 + FPX * (q @ RT) / z, 360 - FPX * (q @ UP) / z], -1)
def ray_dir(x, y): r = FW + RT * ((x - 640) / FPX) - UP * ((y - 360) / FPX); return r / np.linalg.norm(r)
def eye_plane(p0, p1):                                                      # plane through the eye containing the image segment p0-p1: (normal, offset) in site
    a, b = ray_dir(*p0), ray_dir(*p1); n = np.cross(a, b); n /= np.linalg.norm(n); return n, float(n @ E)
TV0 = W0[T0]
def hits(o, dr, tris):
    v0 = tris[:, 0]; e1 = tris[:, 1] - v0; e2 = tris[:, 2] - v0; pv = np.cross(dr, e2); det = np.einsum('ij,ij->i', e1, pv); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - v0
    u = np.einsum('ij,ij->i', tv, pv) * inv; q = np.cross(tv, e1); w = (q @ dr) * inv; t = np.einsum('ij,ij->i', e2, q) * inv; m = ok & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9) & (t > 0); return np.sort(t[m])
# ---------------------------------------------------------------- design (image px for the region / creases, metres for the planes)
P = {'region': [356, 74, 434, 154], 'crease1': [[356, 122], [434, 112]], 'crease2': [[356, 108], [434, 98]], 'cliffCut': 14.0, 'cliffRot': [12.0, 8.0], 'shelfAngle': 55.0}
P.update(PRM)
x0, y0, x1, y1 = P['region']; RB = [eye_plane((x0, y0), (x1, y0)), eye_plane((x1, y0), (x1, y1)), eye_plane((x1, y1), (x0, y1)), eye_plane((x0, y1), (x0, y0))]
c1a, c1b = P['crease1']; c2a, c2b = P['crease2']; PL1, PL2 = eye_plane(c1a, c1b), eye_plane(c2a, c2b)
def side(p, pl): return p @ pl[0] - pl[1]
def in_region(xy): return (xy[..., 0] > x0) & (xy[..., 0] < x1) & (xy[..., 1] > y0) & (xy[..., 1] < y1)
def zone(xy):                                                               # 0 = cliff (below crease1), 1 = shelf, 2 = upper riser (above crease2); image y grows downward
    def above(xy, a, b): return (xy[..., 1] - (a[1] + (b[1] - a[1]) * (xy[..., 0] - a[0]) / (b[0] - a[0]))) < 0
    return np.where(~above(xy, c1a, c1b), 0, np.where(above(xy, c2a, c2b), 2, 1))
# cliff plane C: through the region's centre surface point pushed back along its ray by cliffCut, normal = mean outward surface normal tilted toward camera-right / up
# fit the visible C00 surface inside the region (first-hit points of the survey id map) -> plane (ns, centroid)
HIT, PTm = ID['HIT'], ID['PT']; bx0, by0 = int(ID['box'][0]), int(ID['box'][1]); yy, xx = np.mgrid[0:HIT.shape[0], 0:HIT.shape[1]]
msk = (HIT >= 0) & (xx + bx0 > x0) & (xx + bx0 < x1) & (yy + by0 > y0) & (yy + by0 < y1); Q = PTm[msk]; cen = Q.mean(0); _, _, Vt = np.linalg.svd(Q - cen); ns = Vt[2] if Vt[2] @ (E - cen) > 0 else -Vt[2]
def rot(v, axis, deg): a = math.radians(deg); axis = axis / np.linalg.norm(axis); return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * (axis @ v) * (1 - math.cos(a))
nc = rot(rot(ns, np.cross(ns, -FW), P['cliffRot'][0]), UP, P['cliffRot'][1]); nc /= np.linalg.norm(nc)
pc = cen - ns * P['cliffCut']; PC = (nc, float(nc @ pc))
# crease line L1 = C ∩ eye-plane(crease1); shelf T contains L1, rotated from C about L1 by shelfAngle so that it faces up-ish (receding upward)
L1d = np.cross(nc, PL1[0]); L1d /= np.linalg.norm(L1d); L1p = np.linalg.solve(np.array([nc, PL1[0], L1d]), np.array([PC[1], PL1[1], L1d @ pc]))
nt = rot(nc, L1d, P['shelfAngle'])
if (nt @ UP) < (nc @ UP): nt = rot(nc, L1d, -P['shelfAngle'])
PT_ = (nt, float(nt @ L1p))
L2d = np.cross(nt, PL2[0]); L2d /= np.linalg.norm(L2d); L2p = np.linalg.solve(np.array([nt, PL2[0], L2d]), np.array([PT_[1], PL2[1], L2d @ L1p])); PU = (nc, float(nc @ L2p))
PLANES = [PC, PT_, PU]
def depth_to(plane, dr): n, o = plane; den = dr @ n; return (o - n @ E) / den if abs(den) > 1e-9 else np.inf
# ---------------------------------------------------------------- choose faces: front faces whose projection touches the region (+ margin)
fn = -np.cross(TV0[:, 1] - TV0[:, 0], TV0[:, 2] - TV0[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]; front = ((E - TV0.mean(1)) * fn).sum(1) > 0
PXY = proj(TV0.reshape(-1, 3)).reshape(-1, 3, 2); mrg = 14
touch = front & (PXY[..., 0].max(1) > x0 - mrg) & (PXY[..., 0].min(1) < x1 + mrg) & (PXY[..., 1].max(1) > y0 - mrg) & (PXY[..., 1].min(1) < y1 + mrg)
S = np.where(touch)[0]
# ---------------------------------------------------------------- mesh as soup with per-corner attributes (pos, normal, uv), then subdivide / split the set S
faces = [{'p': TV0[f].copy(), 'n': NCs[f].copy(), 'uv': UC[f].copy(), 'src': int(f), 'sel': bool(f in set(S.tolist()))} for f in range(len(T0))]
def sub4(F):
    p, n, uv = F['p'], F['n'], F['uv']; m = lambda a, b: ((p[a] + p[b]) / 2, (n[a] + n[b]) / 2, (uv[a] + uv[b]) / 2)
    m01, m12, m20 = m(0, 1), m(1, 2), m(2, 0); out = []
    for tri in ((p[0], m01[0], m20[0], n[0], m01[1], m20[1], uv[0], m01[2], m20[2]), (m01[0], p[1], m12[0], m01[1], n[1], m12[1], m01[2], uv[1], m12[2]), (m20[0], m12[0], p[2], m20[1], m12[1], n[2], m20[2], m12[2], uv[2]), (m01[0], m12[0], m20[0], m01[1], m12[1], m20[1], m01[2], m12[2], m20[2])):
        out.append({'p': np.array(tri[0:3]), 'n': np.array(tri[3:6]), 'uv': np.array(tri[6:9]), 'src': F['src'], 'sel': True})
    return out
for _ in range(2):
    nf = []
    for F in faces: nf += sub4(F) if F['sel'] else [F]
    faces = nf
def split(F, pl):
    s = np.array([side(q, pl) for q in F['p']]); eps = 1e-6
    if (s > -eps).all() or (s < eps).all(): return [F]
    pos, neg = [], []
    for i in range(3):
        j = (i + 1) % 3; a = (F['p'][i], F['n'][i], F['uv'][i])
        (pos if s[i] >= 0 else neg).append(a)
        if (s[i] > eps and s[j] < -eps) or (s[i] < -eps and s[j] > eps):
            t = s[i] / (s[i] - s[j]); b = (F['p'][i] + (F['p'][j] - F['p'][i]) * t, F['n'][i] + (F['n'][j] - F['n'][i]) * t, F['uv'][i] + (F['uv'][j] - F['uv'][i]) * t); pos.append(b); neg.append(b)
    out = []
    for poly in (pos, neg):
        for k_ in range(1, len(poly) - 1):
            tri = [poly[0], poly[k_], poly[k_ + 1]]; out.append({'p': np.array([q[0] for q in tri]), 'n': np.array([q[1] for q in tri]), 'uv': np.array([q[2] for q in tri]), 'src': F['src'], 'sel': True})
    return out
for pl in RB + [PL1, PL2]:
    nf = []
    for F in faces: nf += split(F, pl) if F['sel'] else [F]
    faces = nf
faces = [F for F in faces if np.linalg.norm(np.cross(F['p'][1] - F['p'][0], F['p'][2] - F['p'][0])) > 1e-6]
# ---------------------------------------------------------------- weld + T-junction repair
def key(p): return tuple(np.round(p, 4))
VID, VP = {}, []
def vid(p):
    k_ = key(p)
    if k_ not in VID: VID[k_] = len(VP); VP.append(np.array(p, float))
    return VID[k_]
for F in faces: F['v'] = [vid(q) for q in F['p']]
VP = np.array(VP)
cell = 2.0; grid = {}
for i, p in enumerate(VP): grid.setdefault(tuple((p // cell).astype(int)), []).append(i)
def on_edge(a, b):
    pa, pb = VP[a], VP[b]; lo = np.floor(np.minimum(pa, pb) / cell).astype(int) - 1; hi = np.floor(np.maximum(pa, pb) / cell).astype(int) + 1; res = []
    L = np.linalg.norm(pb - pa)
    if L > 60: return []
    for ix in range(lo[0], hi[0] + 1):
        for iy in range(lo[1], hi[1] + 1):
            for iz in range(lo[2], hi[2] + 1):
                for v in grid.get((ix, iy, iz), []):
                    if v in (a, b): continue
                    t = (VP[v] - pa) @ (pb - pa) / (L * L)
                    if 1e-6 < t < 1 - 1e-6 and np.linalg.norm(pa + (pb - pa) * t - VP[v]) < 1e-3: res.append((t, v))
    return [v for _, v in sorted(res)]
fixed = []; repaired = 0
for F in faces:
    if not F['sel']: fixed.append(F); continue
    ring_, ok = [], True
    for i in range(3):
        a, b = F['v'][i], F['v'][(i + 1) % 3]; ring_.append(a); ring_ += on_edge(a, b)
    if len(ring_) == 3: fixed.append(F); continue
    repaired += 1; cbar = F['p'].mean(0); bc = lambda q: np.linalg.lstsq(np.c_[F['p'].T, np.ones(3)].T if False else np.vstack([F['p'].T, np.ones(3)]), np.r_[q, 1], rcond=None)[0]
    def attr(q): w = bc(q); return F['n'].T @ w, F['uv'].T @ w
    nc_, uc_ = attr(cbar); cv = vid(cbar); VP = np.vstack([VP, cbar]) if cv == len(VP) else VP
    for i in range(len(ring_)):
        a, b = ring_[i], ring_[(i + 1) % len(ring_)]; na, ua = attr(VP[a]); nb, ub = attr(VP[b])
        fixed.append({'p': np.array([VP[a], VP[b], cbar]), 'n': np.array([na, nb, nc_]), 'uv': np.array([ua, ub, uc_]), 'v': [a, b, cv], 'src': F['src'], 'sel': True})
faces = fixed
# ---------------------------------------------------------------- move front vertices of the selection along their eye rays
selv = sorted({v for F in faces if F['sel'] for v in F['v']}); newP = {}; zoneOf = {}; clamp = 0; maxpush = 0.0
for v in selv:
    p = VP[v]; xy = proj(p)
    if not in_region(xy) or abs(xy[0] - x0) < 1e-3 or abs(xy[0] - x1) < 1e-3: continue
    dr = (p - E) / np.linalg.norm(p - E); t_all = hits(E, dr, TV0); dv = float(np.linalg.norm(p - E))
    if len(t_all) < 2 or abs(t_all[0] - dv) > 0.5: continue                   # not a front-surface vertex
    z = int(zone(xy)); dp = depth_to(PLANES[z], dr)
    if dp > dv + 1e-6:
        far = t_all[t_all > dv + 0.5]; lim = (far[0] if len(far) else np.inf) - 2.0
        if dp > lim: dp = lim; clamp += 1
        newP[v] = E + dr * dp; zoneOf[v] = z; maxpush = max(maxpush, dp - dv)
for F in faces:
    if not F['sel']: continue
    moved = [v in newP for v in F['v']]; F['p'] = np.array([newP.get(v, VP[v]) for v in F['v']])
    zs = {zoneOf.get(v) for v in F['v']}
    if all(moved) and len(zs) == 1: nrm = PLANES[zs.pop()][0]; F['n'] = np.array([nrm] * 3); F['cut'] = True
    elif any(moved): g_ = -np.cross(F['p'][1] - F['p'][0], F['p'][2] - F['p'][0]); g_ /= max(np.linalg.norm(g_), 1e-12); F['n'] = np.array([g_] * 3); F['cut'] = True
    else: F['cut'] = False
for v, p in newP.items(): VP[v] = p
faces = [F for F in faces if np.linalg.norm(np.cross(F['p'][1] - F['p'][0], F['p'][2] - F['p'][0])) > 1e-4]
TS = np.array([F['p'] for F in faces]); NS = np.array([F['n'] for F in faces]); US = np.array([F['uv'] for F in faces]); VI = np.array([F['v'] for F in faces]); CUT = np.array([F.get('cut', False) for F in faces])
np.savez_compressed(os.path.join(OUT, 'carved.npz'), TS=TS, NS=NS, US=US, VI=VI, VP=VP, CUT=CUT)
REP = {'params': P, 'planes': {k_: {'normal': PLANES[i][0].round(5).tolist(), 'offset': round(PLANES[i][1], 3)} for i, k_ in enumerate(('cliff', 'shelf', 'upperRiser'))},
       'selectedSourceFaces': int(len(S)), 'triangles': {'source': int(len(T0)), 'candidate': int(len(faces)), 'cutFaces': int(CUT.sum())}, 'movedVertices': len(newP), 'clampedToExitMinus2m': clamp, 'maxPushM': round(maxpush, 2), 'tJunctionFacesRepaired': repaired,
       'shelfOffsetM': round(float(PU[1] - PC[1]), 2)}
json.dump(REP, open(os.path.join(OUT, 'carve-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(REP))
