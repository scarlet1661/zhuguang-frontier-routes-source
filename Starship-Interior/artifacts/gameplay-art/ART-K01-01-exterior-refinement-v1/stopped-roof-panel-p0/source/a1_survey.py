# MAIN663 survey: the 69 scope faces of part_02484 (candidate-stern-surface-p4 FBX a0426309), their facets / perimeter / neighbours, projection with
# the scope camera, and the clearance behind them (inward rays + nearest distance) to every other K-01 part (manifest sources, with the installed
# part_02484 itself excluding the scope faces).   Usage: python a1_survey.py <out dir>
import os, sys, json, math, hashlib
import numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
P4 = os.path.join(GA, 'ART-K01-01-exterior-refinement-v1', 'candidate-stern-surface-p4'); sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(P4, 'source')); import k1_fbx
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SCOPE = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Roof663', 'scope.json'), encoding='utf-8')); FB = SCOPE['source']['path']; assert sha(FB) == SCOPE['source']['sha256']
SD = os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); PARTS = {p['id']: p for p in MAN['parts']}
mm = k1_fbx.batch_models(FB, wanted={'part_02484'})['part_02484']; O = np.array(PARTS['part_02484']['origin'], float)
assert (mm['sizes'] == 3).all(); UE = mm['V'] * np.array([100.0, -100.0, 100.0]) + O; TRI = mm['corners'].reshape(-1, 3); TV = UE[TRI]
SEL = np.array(SCOPE['faceNumbersZeroBased']); slots = mm['slots']; assert all(slots[mm['mat'][f]] == 'mat_0239' for f in SEL), set(slots[mm['mat'][f]] for f in SEL)
# geometric normal: UE conversion mirrors -> true normal = -cross
def nrm(t): n = -np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); return n / a[:, None], a / 2
NS, AS = nrm(TV[SEL]); fileN = mm['N'].reshape(-1, 3, 3)[SEL].mean(1) * np.array([1, -1, 1]); agree = float(np.mean(np.sum(NS * (fileN / np.linalg.norm(fileN, axis=1)[:, None]), 1)))
# facets: group by normal (1 deg) and plane offset (1 mm)
facets = []
for i, f in enumerate(SEL):
    for F in facets:
        if NS[i] @ F['n'] > math.cos(math.radians(1.0)) and abs(TV[f][0] @ F['n'] - F['d']) < 0.1: F['faces'].append(int(f)); F['area'] += float(AS[i]); break
    else: facets.append({'n': NS[i], 'd': float(TV[f][0] @ NS[i]), 'faces': [int(f)], 'area': float(AS[i])})
# perimeter of the selection and the faces across it
VP = np.round(UE, 3); key = lambda v: tuple(VP[v]); edges = {}
for f in range(len(TRI)):
    for a, b in ((0, 1), (1, 2), (2, 0)): e = tuple(sorted((key(TRI[f][a]), key(TRI[f][b])))); edges.setdefault(e, []).append(f)
sel = set(SEL.tolist()); perim = [e for e, fs in edges.items() if sum(f in sel for f in fs) == 1]; nbr = sorted({f for e in perim for f in edges[e] if f not in sel})
nbr_slots = {}
for f in nbr: nbr_slots[slots[mm['mat'][f]]] = nbr_slots.get(slots[mm['mat'][f]], 0) + 1
# scope camera (part UE frame): eye + P / Y, fov 52
cam = SCOPE['views']['720']['camera']; E = np.array([float(x.split('=')[1]) for x in cam['eye'].split()]); Pd, Yd = [float(x.split('=')[1]) for x in cam['rot'].split()[:2]]
FW = np.array([math.cos(math.radians(Pd)) * math.cos(math.radians(Yd)), math.cos(math.radians(Pd)) * math.sin(math.radians(Yd)), math.sin(math.radians(Pd))]); RT = np.array([-math.sin(math.radians(Yd)), math.cos(math.radians(Yd)), 0.0]); UP = np.cross(RT, FW)
if UP[2] < 0: UP = -UP
FPX = 640 / math.tan(math.radians(26))
def proj(p): d = np.asarray(p) - E; z = d @ FW; return np.array([640 + FPX * (d @ RT) / z, 360 - FPX * (d @ UP) / z])
PX = np.array([proj(v) for v in TV[SEL].reshape(-1, 3)])
# clearance behind: every other part (manifest sources; part_02484 = this FBX without the scope faces)
lo, hi = TV[SEL].reshape(-1, 3).min(0) - [100, 100, 400], TV[SEL].reshape(-1, 3).max(0) + [100, 100, 20]
OT, ON = [TV[np.setdiff1d(np.arange(len(TRI)), SEL)]], ['part_02484 (other faces)'] * (len(TRI) - len(SEL))
byfbx = {}
for p in MAN['parts']:
    if p.get('fbx') and p['id'] != 'part_02484': byfbx.setdefault(p['fbx'], []).append(p)
for fb, pl in sorted(byfbx.items()):
    path = os.path.join(SD, 'FBX', fb)
    if not os.path.exists(path): continue
    ms = k1_fbx.batch_models(path, wanted={p['id'] for p in pl})
    for p in pl:
        m = ms.get(p['id'])
        if m is None: continue
        U = m['V'] * np.array([100.0, -100.0, 100.0]) + np.array(p['origin'], float)
        if (U.max(0) < lo).any() or (U.min(0) > hi).any(): continue
        T = U[k1_fbx.triangles(m)[:, :] if False else m['corners'][k1_fbx.triangles(m)]]
        keep = (T.max(1) >= lo).all(1) & (T.min(1) <= hi).all(1)
        if keep.any(): OT.append(T[keep]); ON += [p['id']] * int(keep.sum())
OT = np.concatenate(OT); ON = np.array(ON)
def ray(o, d):
    v0 = OT[:, 0]; e1 = OT[:, 1] - v0; e2 = OT[:, 2] - v0; pv = np.cross(d, e2); det = np.einsum('ij,ij->i', e1, pv); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - v0
    u = np.einsum('ij,ij->i', tv, pv) * inv; q = np.cross(tv, e1); w = (q @ d) * inv; t = np.einsum('ij,ij->i', e2, q) * inv; m = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0.01)
    if not m.any(): return None, None
    k = np.where(m)[0][np.argmin(t[m])]; return float(t[k]), str(ON[k])
R = []
for i, f in enumerate(SEL):
    t = TV[f]
    for bc in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
        p = t[0] + (t[1] - t[0]) * bc[0] + (t[2] - t[0]) * bc[1]; dist, who = ray(p - NS[i] * 0.01, -NS[i]); R.append((dist if dist is not None else 1e9, who, int(f), p.round(1).tolist()))
R.sort(key=lambda r: r[0]); hits = {}
for r in R:
    if r[1] not in hits: hits[r[1]] = r[0]
RES = {'source': SCOPE['source'], 'manifestOrigin': O.tolist(), 'faces': len(SEL), 'areaM2': round(float(AS.sum()) / 1e4, 3), 'normalAgreesWithFileNormals': round(agree, 3),
       'facets': [{'normal': F['n'].round(4).tolist(), 'faces': F['faces'], 'areaM2': round(F['area'] / 1e4, 3)} for F in facets], 'perimeterEdges': len(perim), 'neighbourFaces': len(nbr), 'neighbourSlots': nbr_slots,
       'boundsUeCm': [TV[SEL].reshape(-1, 3).min(0).round(2).tolist(), TV[SEL].reshape(-1, 3).max(0).round(2).tolist()], 'camera': {'eye': E.tolist(), 'P': Pd, 'Y': Yd}, 'projectedPx': [PX.min(0).round(1).tolist(), PX.max(0).round(1).tolist()], 'scopeBoundsPx': SCOPE['views']['720']['boundsPx'],
       'inwardRayMinCm': R[0][0], 'inwardRayMin': {'cm': round(R[0][0], 2), 'hit': R[0][1], 'face': R[0][2], 'at': R[0][3]}, 'inwardRayFirstHitByPart': {k: round(v, 2) for k, v in sorted(hits.items(), key=lambda kv: kv[1])[:10]}, 'inwardRayMedianCm': round(float(np.median([r[0] for r in R if r[0] < 1e8])), 1) if any(r[0] < 1e8 for r in R) else None,
       'partsNearby': sorted(set(ON.tolist()))}
json.dump(RES, open(os.path.join(OUT, 'survey.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'geom.npz'), UE=UE, TRI=TRI, SEL=SEL, NS=NS, OT=OT, ON=ON)
print(json.dumps({k: v for k, v in RES.items() if k not in ('partsNearby',)}, ensure_ascii=False, indent=0)[:4000]); print('nearby parts', len(RES['partsNearby']))
