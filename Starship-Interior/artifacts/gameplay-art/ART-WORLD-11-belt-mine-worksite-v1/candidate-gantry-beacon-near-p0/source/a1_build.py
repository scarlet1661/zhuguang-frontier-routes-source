# MAIN666 belt-mine gantry beacon: private near-range head for belt_mine/reuse04 / reuse05 (Claude, one attempt). Base = the installed LOD
# (forcedLod 3 -> LOD2) ART-WORLD-02-near-stations-v1/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx. The 36 StructureDark polygons (crossbeam,
# stand, shared mounting face) are copied verbatim (positions, normals, UV, tangents, smoothing, order); only the 60 Beacon polygons (the 4.25 m 60-face
# ball) are replaced by: a dark seat cup, a short lit glass band, a dark cover rim (40 cm thick, the line that crosses the orange from the cockpit) and
# the lit cover dome - all inside the original head envelope (r <= 212.5 cm, z -20..420 cm in the file frame), same two slots, same pivot / Lcl
# rotation / units (raw-preserving FBX edit, k6_fbxio).   Usage: python a1_build.py <out dir>
import os, sys, json, math, hashlib
import numpy as np
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as F
SRC = os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1', 'fbx', 'SM_W02_Relay_MastBeacons_C0_LOD2.fbx'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(SRC); new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
g = [n for n in [n for n in new['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
V = arr(g.one('Vertices')).reshape(-1, 3); P = arr(g.one('PolygonVertexIndex')); ends = np.where(P < 0)[0]; st = np.r_[0, ends[:-1] + 1]; C = P.copy(); C[ends] = -C[ends] - 1; TRI = C.reshape(-1, 3)
MAT = arr(g.one('LayerElementMaterial').one('Materials')); SMO = arr(g.one('LayerElementSmoothing').one('Smoothing'))
LN = g.one('LayerElementNormal'); NT = arr(LN.one('Normals')).reshape(-1, 3); NIX = arr(LN.one('NormalsIndex'))
LU = g.one('LayerElementUV'); UVT = arr(LU.one('UV')).reshape(-1, 2); UVI = arr(LU.one('UVIndex')); TA = arr(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3); BI = arr(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3)
dark = np.where(MAT == 0)[0]; assert len(dark) == 36 and (MAT == 1).sum() == 60
# winding convention of the source: outward normal = sign * cross(raw)
t0 = V[TRI[dark[0]]]; SIGN = 1.0 if np.cross(t0[1] - t0[0], t0[2] - t0[0]) @ NT[NIX[3 * dark[0]]] > 0 else -1.0
# ---------------------------------------------------------------- the new head (file cm, axis = z through (0, 0))
SEG = 24; ang = np.arange(SEG) * 2 * math.pi / SEG
TV, TS, TF, TN = [], [], [], []                                              # triangles, slot, smooth flag, per-corner normals
def ring(r, z): return np.stack([r * np.cos(ang), r * np.sin(ang), np.full(SEG, z)], 1)
def band(r0, z0, r1, z1, slot, smooth=False, n0=None, n1=None):
    A_, B_ = ring(r0, z0), ring(r1, z1)
    for i in range(SEG):
        j = (i + 1) % SEG; quad = [A_[i], A_[j], B_[j], B_[i]]
        for tri, ns in (((quad[0], quad[1], quad[2]), (n0[i], n0[j], n1[j]) if smooth else None), ((quad[0], quad[2], quad[3]), (n0[i], n1[j], n1[i]) if smooth else None)):
            TV.append(np.array(tri)); TS.append(slot); TF.append(smooth); TN.append(ns)
def cap(r, z, slot, up):
    A_ = ring(r, z); c = np.array([0.0, 0.0, z])
    for i in range(SEG):
        j = (i + 1) % SEG; TV.append(np.array([c, A_[i], A_[j]] if up else [c, A_[j], A_[i]])); TS.append(slot); TF.append(False); TN.append(None)
CUP = [(165.0, -20.0), (190.0, 70.0)]; GLASS_R = 180.0; SK = (70.0, 110.0); RIM = (205.0, 110.0, 150.0); DOME_R, DOME_Z0, DOME_TOP = 178.0, 150.0, 420.0
cap(CUP[0][0], CUP[0][1], 0, up=False)                                       # cup bottom (inside the stand top)
band(CUP[0][0], CUP[0][1], CUP[1][0], CUP[1][1], 0)                          # cup outer wall, flaring
band(CUP[1][0], CUP[1][1], GLASS_R, CUP[1][1], 0)                            # cup top lip (annulus) up to the glass
nsk = np.stack([np.cos(ang), np.sin(ang), np.zeros(SEG)], 1)
band(GLASS_R, SK[0], GLASS_R, SK[1], 1, True, nsk, nsk)                      # lit glass band between cup and rim
band(GLASS_R, RIM[1], RIM[0], RIM[1], 0)                                     # rim underside (annulus, faces down)
band(RIM[0], RIM[1], RIM[0], RIM[2], 0)                                      # rim outer face (40 cm)
band(RIM[0], RIM[2], DOME_R, RIM[2], 0)                                      # rim top (annulus) up to the dome
zs = DOME_Z0 + (DOME_TOP - DOME_Z0) * np.sin(np.linspace(0, math.pi / 2, 8))    # dome rings, finer near the top
rs = DOME_R * np.sqrt(np.clip(1 - ((zs - DOME_Z0) / (DOME_TOP - DOME_Z0)) ** 2, 0, 1)); a2, b2 = DOME_R, DOME_TOP - DOME_Z0
def dn(r, z): n = np.stack([r * np.cos(ang) / a2 ** 2, r * np.sin(ang) / a2 ** 2, np.full(SEG, (z - DOME_Z0) / b2 ** 2)], 1); return n / np.linalg.norm(n, axis=1)[:, None]
for k in range(len(zs) - 2): band(rs[k], zs[k], rs[k + 1], zs[k + 1], 1, True, dn(rs[k], zs[k]), dn(rs[k + 1], zs[k + 1]))
Ak = ring(rs[-2], zs[-2]); nk = dn(rs[-2], zs[-2]); apex = np.array([0.0, 0.0, DOME_TOP])
for i in range(SEG):
    j = (i + 1) % SEG; TV.append(np.array([Ak[i], Ak[j], apex])); TS.append(1); TF.append(True); TN.append((nk[i], nk[j], np.array([0, 0, 1.0])))
TV = np.array(TV)
# outward orientation: flip any triangle whose geometric normal points towards the axis / downward wrongly (for annuli use the intended up / down)
for k, t in enumerate(TV):
    n = SIGN * np.cross(t[1] - t[0], t[2] - t[0]); c = t.mean(0); radial = np.array([c[0], c[1], 0.0])
    want = None
    if abs(n[2]) > 0.95 * np.linalg.norm(n):                                 # flat annulus / cap: rim underside and cup bottom face down, others up
        want = -1 if (abs(c[2] - RIM[1]) < 1e-6 or abs(c[2] - CUP[0][1]) < 1e-6) else 1; ok = np.sign(n[2]) == want
    else: ok = n @ radial >= 0 or (c[2] > DOME_Z0 and n[2] > 0)
    if not ok: TV[k] = t[[0, 2, 1]]; TN[k] = None if TN[k] is None else (TN[k][0], TN[k][2], TN[k][1])
# envelope
R = np.hypot(TV[..., 0], TV[..., 1]); assert R.max() <= 212.5 + 1e-6 and TV[..., 2].min() >= -20 - 1e-6 and TV[..., 2].max() <= 420 + 1e-6
# ---------------------------------------------------------------- assemble: dark polygons verbatim first, then the head
keepv = np.unique(TRI[dark]); vmap = {int(v): i for i, v in enumerate(keepv)}; V2 = [V[v] for v in keepv]; key = {}
def vid(p):
    k = tuple(np.round(p, 4))
    if k not in key: key[k] = len(V2); V2.append(np.array(p, float))
    return key[k]
TRI2 = [[vmap[int(v)] for v in TRI[f]] for f in dark] + [[vid(p) for p in t] for t in TV]; TRI2 = np.array(TRI2); NF2 = len(TRI2); NFD = len(dark)
dc = np.array([3 * f + j for f in dark for j in range(3)])
NT2 = list(NT[NIX[dc]]); NIX2 = list(range(len(dc))); UV2 = list(UVT[UVI[dc]]); UVI2 = list(range(len(dc))); TA2 = list(TA[dc]); BI2 = list(BI[dc])
MAT2 = list(MAT[dark]) + TS; SMO2 = list(SMO[dark]) + [1 if f else 0 for f in TF]
for k, t in enumerate(TV):
    n = SIGN * np.cross(t[1] - t[0], t[2] - t[0]); n = n / np.linalg.norm(n); ax = int(np.abs(n).argmax())
    uv = [((p[1], p[2]) if ax == 0 else (p[0], p[2]) if ax == 1 else (p[0], p[1])) for p in t]; uv = [(a / 200.0, b / 200.0) for a, b in uv]
    for j in range(3):
        NT2.append(TN[k][j] if TN[k] is not None else n); NIX2.append(len(NT2) - 1); UV2.append(uv[j]); UVI2.append(len(UV2) - 1)
    e1, e2 = t[1] - t[0], t[2] - t[0]; d1, d2 = np.subtract(uv[1], uv[0]), np.subtract(uv[2], uv[0]); r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-12 else (e1, e2)
    for j in range(3):
        nn = NT2[-3 + j]; tt = Tt - nn * (Tt @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TA2.append(tt); BI2.append(np.cross(nn, tt) * sg)
CI2 = TRI2.ravel(); PVI2 = CI2.copy(); PVI2[2::3] = -PVI2[2::3] - 1
first = {}
for c in range(len(CI2)):
    f, j = divmod(c, 3); a, b = TRI2[f][j], TRI2[f][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
EDG = sorted(first.values())
put(g.one('Vertices'), 'd', np.array(V2)); put(g.one('PolygonVertexIndex'), 'i', PVI2.astype(np.int32)); put(g.one('Edges'), 'i', np.array(EDG, np.int32))
put(LN.one('Normals'), 'd', np.array(NT2)); put(LN.one('NormalsIndex'), 'i', np.array(NIX2, np.int32)); put(LU.one('UV'), 'd', np.array(UV2)); put(LU.one('UVIndex'), 'i', np.array(UVI2, np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA2)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BI2))
put(g.one('LayerElementMaterial').one('Materials'), 'i', np.array(MAT2, np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.array(SMO2, np.int32))
NAME = 'SM_W11_GantryBeaconNear_C0'; data = F.write_bytes(new); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
REP = {'source': {'path': os.path.relpath(SRC, GAME).replace(os.sep, '/'), 'sha256': sha(SRC)}, 'candidate': {'path': 'fbx/%s.fbx' % NAME, 'sha256': hashlib.sha256(data).hexdigest()},
       'triangles': {'source': int(len(TRI)), 'candidate': int(NF2), 'keptDarkVerbatim': NFD, 'head': int(len(TV)), 'bySlot': {'MI_AGP006_StructureDark': int(sum(1 for m in MAT2 if m == 0)), 'MI_AGP006_Beacon': int(sum(1 for m in MAT2 if m == 1))}},
       'headCm': {'cup': CUP, 'glassBand': {'r': GLASS_R, 'z': SK}, 'rim': {'r': RIM[0], 'z': RIM[1:]}, 'dome': {'r': DOME_R, 'z': [DOME_Z0, DOME_TOP]}, 'segments': SEG}, 'envelope': {'rMaxCm': round(float(R.max()), 3), 'zCm': [float(TV[..., 2].min()), float(TV[..., 2].max())], 'source': {'r': 212.5, 'z': [-20, 420]}},
       'windingSign': SIGN}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); np.save(os.path.join(OUT, 'head_tris_cm.npy'), TV); np.save(os.path.join(OUT, 'head_slot.npy'), np.array(TS))
print(json.dumps({k: REP[k] for k in ('triangles', 'envelope')}))
