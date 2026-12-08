# ART-K01-01 starboard surface continuity (Claude, MAIN423): return the designed normal field to one continuous painted surface of the installed starboard
# shoulder. numpy only, no Blender, no re-export: the installed FBX is edited as a node tree (k6_fbxio); only the normal layer and the UV0 tangent / binormal
# layers change, and only on the listed corners. Positions, topology, both UV sets, material indices, slots and every other record keep the installed bytes.
# FINDING: on the twisted upper-side surface the source part carries designed explicit normals that shade its zigzag triangles as one even surface. The MAIN412
# rebuild replaced many of them by a blend of face directions ("b" in normal-sources.json: soft crease / soft facet line). Across a real crease that blend is the
# accepted soft edge. Inside the twisted surface the face directions alternate from triangle to triangle, so the blend draws stepped light and dark blocks.
# RULE: a "b" corner is a facet-line blend when its vertex does not lie on an edge that is hard in the source (source corner normals more than hardDeg apart)
# and not on an open edge of the source. Such a corner returns to the source normal field: the corner normals of the source triangle it lies on, interpolated at
# its position (exact source normals at source vertices). Corners on source-hard edges (the accepted soft creases), "s" corners and "t" twist corners stay.
# REGION: the connected set of installed faces with a facet-line blend corner that contains the faces located in the engineering original (seed box), nothing else.
# Tangents: on every changed corner the UV0 tangent is made perpendicular to the new normal and the binormal follows with its old handedness.
# Usage: python k13_restore.py <游戏 root> <params json> <out dir>
import sys, os, json, hashlib, math, collections, time
import numpy as np
G, PARAMS, OUT = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']; RU = PR['rule']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return rel if os.path.isabs(rel) else os.path.join(G, rel.replace('/', os.sep))
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
for d in ('fbx', 'data'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
BASEP = gp(PR['base']['fbx']); assert sha(BASEP) == PR['base']['sha256']; NSP = gp(PR['normalSources']['path']); assert sha(NSP) == PR['normalSources']['sha256']
MAN = {p['id']: p for p in json.load(open(os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'), encoding='utf-8'))['parts']}; SRCP = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'FBX', MAN[PID]['fbx'])
def geom(mm):
    assert (mm['sizes'] == 3).all(); CI = mm['starts'][:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; return CI, P, mm['N'].astype(np.float64)[CI], AR, cr / np.maximum(2 * AR, 1e-30)[:, None]
B = k1_fbx.batch_models(BASEP, wanted={PID})[PID]; S = k1_fbx.batch_models(SRCP, wanted={PID})[PID]; CI, P, CN, AR, FN = geom(B); sCI, sP, sCN, sAR, sFN = geom(S); nT = len(P)
LET = np.array(list(json.load(open(NSP, encoding='utf-8'))['parts'][PID])).reshape(nT, 3)
# ---------------------------------------------------------------- installed face -> the source face it lies on (same plane, centre inside)
cen = P.mean(1); MAP = np.full(nT, -1)
def bary(s, pts):
    v0, v1, v2 = sP[s, 1] - sP[s, 0], sP[s, 2] - sP[s, 0], pts - sP[s, 0]; d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1; d20, d21 = v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; return np.stack([1 - v - w, v, w], -1)
for s in range(len(sP)):
    if sAR[s] < 1e-12: continue
    cand = np.nonzero(((FN @ sFN[s]) > math.cos(math.radians(1.0))) & (np.abs((cen - sP[s, 0]) @ sFN[s]) < 5e-4) & (MAP < 0))[0]
    if len(cand): w = bary(s, cen[cand]); MAP[cand[(w >= -1e-4).all(1)]] = s
assert (MAP >= 0).all(), 'an installed face lies on no source face'
# ---------------------------------------------------------------- source edges that are hard (or open): a vertex on one of them belongs to a crease, not to a facet line
key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); E = {}
for f in range(len(sP)):
    if sAR[f] < 1e-12: continue
    for c in range(3): a, b = key(sP[f, c]), key(sP[f, (c + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((f, c))
HA, HB, HF = [], [], []
for k, fs in E.items():
    f1, c1 = fs[0]; HA.append(sP[f1, c1]); HB.append(sP[f1, (c1 + 1) % 3]); HF.append(180.0 if len(fs) != 2 else float(angd(sFN[fs[0][0]], sFN[fs[1][0]])))        # an open source edge counts as a crease
HA, HB, HF = np.array(HA), np.array(HB), np.array(HF); HD = HB - HA; HL2 = np.maximum((HD * HD).sum(1), 1e-30)
def strongest_fold(pts):                                                                               # largest fold among the source edges that pass through each point (within onEdgeCm)
    out = np.zeros(len(pts))
    for s in range(0, len(pts), 1500):
        q = pts[s:s + 1500]; t = np.clip(((q[:, None, :] - HA[None]) * HD[None]).sum(-1) / HL2[None], 0, 1); d = np.linalg.norm(q[:, None, :] - (HA[None] + t[..., None] * HD[None]), axis=-1) * 100; out[s:s + 1500] = np.where(d < RU['onEdgeCm'], HF[None], 0).max(1)
    return out
SFOLD = strongest_fold(P.reshape(-1, 3)).reshape(nT, 3); ONH = SFOLD >= RU['creaseFoldDeg']; FACET = (LET == 'b') & ~ONH     # facet-line blend corners: no real crease passes through their vertex
# ---------------------------------------------------------------- region: faces with a facet-line blend corner, connected over shared vertices, containing the located faces
VK = [[key(P[f, c]) for c in range(3)] for f in range(nT)]; has = FACET.any(1); V2F = {}
for f in np.nonzero(has)[0]:
    for c in range(3): V2F.setdefault(VK[f][c], []).append(int(f))
comp = np.full(nT, -1); nc = 0
for f0 in np.nonzero(has)[0]:
    if comp[f0] >= 0: continue
    comp[f0] = nc; q = [int(f0)]
    while q:
        f = q.pop()
        for c in range(3):
            for g in V2F[VK[f][c]]:
                if comp[g] < 0: comp[g] = nc; q.append(g)
    nc += 1
# the located faces: first hits of the engineering rear camera in the seed pixel box (1080p frame), this part only
cam = PR['camera']; Wd, Hd = cam['frame']; o = np.array(MAN[PID]['origin'])
def Bf(ue): ue = np.asarray(ue, dtype=np.float64); return np.stack([ue[..., 0], -ue[..., 1], ue[..., 2]], -1) / 100.0
eye = Bf(cam['eyeUeCm']); fw = Bf(cam['targetUeCm']) - eye; fw /= np.linalg.norm(fw); right = np.cross(fw, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, fw); fpx = (Wd / 2) / math.tan(math.radians(cam['fovH'] / 2)); PB = P + np.array([o[0], -o[1], o[2]]) / 100.0
b = PR['seedBoxPx']; X, Y = np.meshgrid(np.arange(b[0], b[2]) + 0.5, np.arange(b[1], b[3]) + 0.5); D = unit(fw[None, None, :] + ((X - Wd / 2) / fpx)[..., None] * right + (-(Y - Hd / 2) / fpx)[..., None] * up).reshape(-1, 3); A0, E1, E2 = PB[:, 0], PB[:, 1] - PB[:, 0], PB[:, 2] - PB[:, 0]; hit = np.full(len(D), -1)
for s in range(0, len(D), 1200):
    d = D[s:s + 1200]; pv = np.cross(d[:, None, :], E2[None]); det = (pv * E1[None]).sum(-1); inv = 1.0 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = eye[None, None, :] - A0[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, E1[None]); v = (d[:, None, :] * qv).sum(-1) * inv; t = (E2[None] * qv).sum(-1) * inv
    t = np.where((u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-4), t, np.inf); j = t.argmin(1); hit[s:s + 1200] = np.where(np.isfinite(t[np.arange(len(d)), j]), j, -1)
px = collections.Counter(hit[hit >= 0].tolist()); bycomp = collections.Counter()
for f, n in px.items(): bycomp[int(comp[f])] += n
seedc = [c for c, n in bycomp.most_common() if c >= 0 and n >= RU['minSeedPixels']]; REG = np.isin(comp, seedc) if PR['region'] == 'located' else has
# ---------------------------------------------------------------- new normals
NEWN = CN.copy(); rows = []
for f in np.nonzero(REG)[0]:
    s = int(MAP[f])
    for c in np.nonzero(FACET[f])[0]:
        w = np.clip(bary(s, P[f, c][None])[0], 0, 1); n = unit((sCN[s] * w[:, None]).sum(0)).astype(np.float32).astype(np.float64)
        if float(angd(n, CN[f, c])) > RU['minChangeDeg']: NEWN[f, c] = n; rows.append((int(f), int(c), s))
chg = np.abs(NEWN - CN).max(-1) > 0; mv = angd(CN[chg], NEWN[chg]) if chg.any() else np.zeros(1)
# ---------------------------------------------------------------- the FBX: normal layer + UV0 tangent / binormal layers on the changed corners
doc = fx.read(BASEP); assert fx.write_bytes(doc) == doc['bytes']; geo = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry'); ln = geo.one('LayerElementNormal')
assert fx.value(ln.one('MappingInformationType').props[0]) == b'ByPolygonVertex' and fx.value(ln.one('ReferenceInformationType').props[0]) == b'IndexToDirect'
nv = fx.value(ln.one('Normals').props[0]).reshape(-1, 3); ni = fx.value(ln.one('NormalsIndex').props[0]); assert np.array_equal(nv[ni].reshape(-1, 3), B['N']); add = {}; lst = []; ni2 = ni.copy()
for f, c in zip(*np.nonzero(chg)):
    t = tuple(NEWN[f, c].tolist())
    if t not in add: add[t] = len(nv) + len(lst); lst.append(NEWN[f, c])
    ni2[CI[f, c]] = add[t]
ln.one('Normals').props[0] = fx.array('d', np.concatenate([nv.ravel(), np.asarray(lst).ravel()])); ln.one('NormalsIndex').props[0] = fx.array('i', ni2); rec = ['LayerElementNormal/Normals', 'LayerElementNormal/NormalsIndex']
uv0 = PR['uv0Name'].encode(); lt = [n for n in geo.find('LayerElementTangent') if fx.value(n.one('Name').props[0]) == uv0]; lb = [n for n in geo.find('LayerElementBinormal') if fx.value(n.one('Name').props[0]) == uv0]; tan = {}
if lt and lb:
    lt, lb = lt[0], lb[0]; assert fx.value(lt.one('ReferenceInformationType').props[0]) == b'Direct' == fx.value(lb.one('ReferenceInformationType').props[0])
    TV = fx.value(lt.one('Tangents').props[0]).reshape(-1, 3).copy(); BV = fx.value(lb.one('Binormals').props[0]).reshape(-1, 3).copy(); assert len(TV) == len(B['corners']) == len(BV); worst = 0.0
    for f, c in zip(*np.nonzero(chg)):
        i = CI[f, c]; n0, n1, t0, b0 = CN[f, c], NEWN[f, c], TV[i].astype(np.float64), BV[i].astype(np.float64); sgn = 1.0 if float(np.cross(n0, t0) @ b0) >= 0 else -1.0
        t1 = t0 - n1 * float(t0 @ n1); assert np.linalg.norm(t1) > 1e-6; t1 = unit(t1); b1 = unit(np.cross(n1, t1)) * sgn; worst = max(worst, float(angd(t0, t1))); TV[i] = t1; BV[i] = b1
    lt.one('Tangents').props[0] = fx.array('d', TV.ravel()); lb.one('Binormals').props[0] = fx.array('d', BV.ravel()); rec += ['LayerElementTangent(%s)/Tangents' % PR['uv0Name'], 'LayerElementBinormal(%s)/Binormals' % PR['uv0Name']]; tan = {'layer': PR['uv0Name'], 'cornersUpdated': int(chg.sum()), 'maxTangentTurnDeg': round(worst, 2)}
FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); tmp = FBXP + '.tmp'; open(tmp, 'wb').write(fx.write_bytes(doc)); os.replace(tmp, FBXP)
C2 = k1_fbx.batch_models(FBXP, wanted={PID})[PID]; assert np.array_equal(C2['N'], NEWN.reshape(-1, 3)) and np.array_equal(C2['V'], B['V']) and np.array_equal(C2['corners'], B['corners']) and np.array_equal(C2['mat'], B['mat']) and C2['slots'] == B['slots'] and all(np.array_equal(C2['UV'][k], B['UV'][k]) for k in B['UV'])
ue = lambda p: [round(float(x), 1) for x in (p * np.array([100.0, -100.0, 100.0]) + o)]; rf = np.nonzero(REG)[0]; box = (P[rf].reshape(-1, 3) * np.array([100.0, -100.0, 100.0]) + o) if len(rf) else np.zeros((1, 3))
LOG = {'task': PR['task'], 'part': PID, 'name': MAN[PID]['name'], 'base': PR['base'], 'rule': RU, 'regionMode': PR['region'], 'seedBoxPx': b, 'camera': cam,
       'located': {'pixelsOnThePart': int((hit >= 0).sum()), 'facesHit': len(px), 'pixelsByBlendComponent': {str(k): v for k, v in bycomp.most_common(6)}, 'componentsTaken': seedc},
       'letters': dict(collections.Counter(LET.ravel().tolist())), 'blendCorners': {'all': int((LET == 'b').sum()), 'onASourceHardEdge_keptAsSoftCrease': int(((LET == 'b') & ONH).sum()), 'facetLine': int(FACET.sum()), 'facetLineComponents': nc, 'facetLineInRegion': int(FACET[REG].sum())},
       'region': {'faces': int(len(rf)), 'areaM2': round(float(AR[rf].sum()), 3), 'ueCmBox': [box.min(0).round(1).tolist(), box.max(0).round(1).tolist()], 'sourceFaces': int(len(set(MAP[rf].tolist())))},
       'changed': {'corners': int(chg.sum()), 'triangles': int(chg.any(1).sum()), 'normalEntriesAdded': len(lst), 'moveDeg': {'median': round(float(np.median(mv)), 2), 'p90': round(float(np.percentile(mv, 90)), 2), 'max': round(float(mv.max()), 2)},
                   'lettersOfChangedCorners': dict(collections.Counter(LET[chg].tolist())), 'twistCornersChanged': int((chg & (LET == 't')).sum())}, 'tangents': tan,
       'fbx': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP), 'bytes': os.path.getsize(FBXP), 'changedRecords': rec}, 'seconds': round(time.time() - T0, 1)}
json.dump(LOG, open(os.path.join(OUT, 'data', 'restore-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'rule': 'corner = [triangle, corner 0..2] in the polygon order of the FBX; old / new = unit normals in the file frame (x forward, -y starboard, z up); sourceFace = polygon of the source part whose corner normals were interpolated; atUeCm = corner position in ship space',
           'part': PID, 'base': PR['base'], 'candidate': LOG['fbx'], 'columns': ['triangle', 'corner', 'oldX', 'oldY', 'oldZ', 'newX', 'newY', 'newZ', 'moveDeg', 'sourceFace', 'atUeCm'],
           'corners': [[f, c] + [round(float(x), 6) for x in CN[f, c]] + [round(float(x), 6) for x in NEWN[f, c]] + [round(float(angd(CN[f, c], NEWN[f, c])), 2), s, ue(P[f, c])] for f, c, s in rows]},
          open(os.path.join(OUT, 'data', 'changed-corners.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
print('K13_RESTORE_OK', json.dumps({k: LOG[k] for k in ('located', 'blendCorners', 'region', 'changed', 'tangents', 'fbx')}, ensure_ascii=False))
