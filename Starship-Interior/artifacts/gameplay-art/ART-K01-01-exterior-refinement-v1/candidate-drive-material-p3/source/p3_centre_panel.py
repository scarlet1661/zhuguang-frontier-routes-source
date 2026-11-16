# ART-K01-01 MAIN577 drive material - backup (Claude, read-only): what is the large central grey panel between the engines in the rear whole-ship frame?
# No mesh / texture / material / light change and no render: rays are cast in numpy from the contract rear camera (eye / target / FOV 64, same basis as the scene:
# right = up_world x forward) through a 4 px grid over the panel in the MAIN577 r7 ordinary rear capture, against every triangle of every manifest visual part that
# projects into the region (source batch FBX; part_02484 = the engineering-corrected r7 FBX; the installed private skins of other parts change no geometry). The hit part / slot is grown into the exact connected, near-coplanar face set; its neighbours
# (other parts within 1 cm), material definition and manifest record are listed. Writes centre-panel.json and an engineering scope diagram drawn on the existing
# r7 capture (yellow: the whole projected face set, mostly occluded by the casings / cowls; red dots: grid samples whose first hit is that face set; blue: the
# sampled region) - an engineering annotation, not a player image.
# Usage: python p3_centre_panel.py <out dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k1_fbx
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-drive-material-main577.json'), encoding='utf-8-sig'))
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
BL = [b for b in CT['baselines'] if b['view'] == 'rear' and b['height'] == 720][0]; assert sha(BL['path']) == BL['sha256']; CAP = Image.open(BL['path']).convert('RGB')
COR = [s['path'] for s in CT['sources'] if s['path'].endswith(os.path.join('corrected', 'part_02484.fbx'))][0]
cam = CT['cameras']['rear']; e = np.array(cam['eyeCm'], float); t = np.array(cam['targetCm'], float); fw = (t - e) / np.linalg.norm(t - e); rt = np.cross([0, 0, 1.0], fw); rt /= np.linalg.norm(rt); up = np.cross(fw, rt)
kf = 640 / math.tan(math.radians(cam['horizontalFov'] / 2))
def proj(P): d = P - e; z = d @ fw; return np.stack([640 + (d @ rt) / z * kf, 360 - (d @ up) / z * kf], -1)
SD = os.path.join(LAB, 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); MATS = {m['id']: m for m in MAN['materials']}; SC = np.array([100.0, -100.0, 100.0])
X0, X1, Y0, Y1 = 330, 490, 360, 500                                                   # the panel region of the 720 capture (between the two engines)
sel = [p for p in MAN['parts'] if p.get('fbx') and p.get('slots')]                       # every part: occluders are kept by their projection, not by position
byb = {}
for p in sel: byb.setdefault(p['fbx'], []).append(p)
TR, OW, FI, SL = [], [], [], []; MODELS = {}
for fb, ps in sorted(byb.items()):
    mm_all = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), {p['id'] for p in ps})
    for p in ps:
        mm = k1_fbx.batch_models(COR, {'part_02484'})['part_02484'] if p['id'] == 'part_02484' else mm_all.get(p['id'])
        if mm is None: continue
        tri = k1_fbx.triangles(mm); W = mm['V'] * SC + np.array(p['origin']); T = W[mm['corners'][tri]]; pidx = np.repeat(np.arange(len(mm['sizes'])), mm['sizes'] - 2)
        Q = proj(T.reshape(-1, 3)).reshape(-1, 3, 2); keep = (Q[..., 0].max(1) >= X0 - 40) & (Q[..., 0].min(1) <= X1 + 40) & (Q[..., 1].max(1) >= Y0 - 40) & (Q[..., 1].min(1) <= Y1 + 40)
        MODELS[p['id']] = (p, mm, T, pidx)
        if keep.any(): TR.append(T[keep]); OW += [p['id']] * int(keep.sum()); FI.append(np.where(keep)[0]); SL.append(mm['mat'][pidx[keep]])
TR = np.concatenate(TR); FI = np.concatenate(FI); SL = np.concatenate(SL); OW = np.array(OW)
v0, e1, e2 = TR[:, 0], TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]
def hit(px, py):
    d = fw + ((px - 640) / kf) * rt - ((py - 360) / kf) * up; d /= np.linalg.norm(d)
    pp = np.cross(d, e2); det = (e1 * pp).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = e - v0; u = (s * pp).sum(1) * inv
    q = np.cross(s, e1); v = (q * d).sum(1) * inv; tt = (e2 * q).sum(1) * inv; m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0)
    if not m.any(): return None
    i = np.where(m)[0][np.argmin(tt[m])]; return i
samples = []
for py in range(Y0, Y1 + 1, 4):
    for px in range(X0, X1 + 1, 4):
        i = hit(px + 0.5, py + 0.5)
        if i is not None: samples.append((px, py, OW[i], int(FI[i]), int(SL[i])))
cnt = {}
for s in samples: cnt[(s[2], s[4])] = cnt.get((s[2], s[4]), 0) + 1
top = sorted(cnt.items(), key=lambda kv: -kv[1])
pid, s0 = top[0][0]; fh = {}                                                           # seed: the most-hit face of the most-hit part / slot
for s_ in samples:
    if s_[2] == pid and s_[4] == s0: fh[s_[3]] = fh.get(s_[3], 0) + 1
f0 = max(fh, key=fh.get)
p, mm, T, pidx = MODELS[pid]; p = dict(p, slots=mm['slots'])
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
WK = {}; Wv = np.array([WK.setdefault(tuple(np.round(q, 4)), len(WK)) for q in T.reshape(-1, 3)]).reshape(-1, 3)
v2f = {}
for f in range(len(T)):
    for v in Wv[f]: v2f.setdefault(v, []).append(f)
slot_of = mm['mat'][pidx]; region = {f0}; stack = [f0]
while stack:                                                                           # same slot, connected, normal within 12 degrees of the seed
    f = stack.pop()
    for v in Wv[f]:
        for g in v2f[v]:
            if g not in region and slot_of[g] == slot_of[f0] and abs(n[g] @ n[f0]) > math.cos(math.radians(12)): region.add(g); stack.append(g)
R = sorted(region); RT = T[R]; area = float(0.5 * np.linalg.norm(np.cross(RT[:, 1] - RT[:, 0], RT[:, 2] - RT[:, 0]), axis=1).sum()) / 1e4
polys = sorted({int(pidx[f]) for f in R}); slot = p['slots'][slot_of[f0]]
# neighbours: other parts with triangles within 1 cm of the face set box (+1 cm) - exact triangle distance
sys.path.insert(0, os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
sys.path.insert(0, os.path.join(LAB, 'Tools', 'Surface577')); import mesh_distance as MD
lo, hi = RT.reshape(-1, 3).min(0) - 30, RT.reshape(-1, 3).max(0) + 30; NBR = []
for qid, (qp, qm, QT, _) in MODELS.items():
    if qid == pid: continue
    k = np.all(QT.min(1) <= hi, 1) & np.all(QT.max(1) >= lo, 1)
    if not k.any(): continue
    d = MD.mesh_dist(RT, QT[k], G.tri_dist); NBR.append({'part': qid, 'name': qp['name'], 'minCm': round(d[0], 2), 'pointOnPanelCm': np.round(d[3], 1).tolist(), 'slots': qp['slots']})
NBR.sort(key=lambda r: r['minCm'])
same_part_other = sorted({p['slots'][s] for s in set(slot_of.tolist())})
md = MATS.get(slot, {})
REP = {'schema': 'p3-centre-panel/1', 'task': 'MAIN577 drive material backup (read-only)', 'camera': cam, 'capture': {'path': rel(BL['path']), 'sha256': BL['sha256']}, 'regionPx720': [X0, Y0, X1, Y1],
       'hitsByPartSlot': [{'part': k[0], 'name': MODELS[k[0]][0]['name'], 'slot': MODELS[k[0]][1]['slots'][k[1]], 'samples': v} for k, v in top[:8]], 'samples': len(samples),
       'panel': {'part': pid, 'name': p['name'], 'batch': p['fbx'], 'batchSha256': sha(os.path.join(SD, 'FBX', p['fbx'])) if pid != 'part_02484' else None, 'sourceFbxUsed': rel(COR) if pid == 'part_02484' else rel(os.path.join(SD, 'FBX', p['fbx'])),
                 'slot': slot, 'material': {k: md.get(k) for k in ('name', 'shader', 'color', 'metallic', 'roughness')}, 'faceSet': {'rule': 'connected faces of the hit slot within 12 degrees of the seed face normal', 'triangles': len(R), 'sourcePolygons': polys, 'areaM2': round(area, 3),
                 'boundsShipCm': [RT.reshape(-1, 3).min(0).round(1).tolist(), RT.reshape(-1, 3).max(0).round(1).tolist()], 'normal': n[f0].round(3).tolist()}, 'partSlots': p['slots'], 'manifest': {k: p.get(k) for k in ('id', 'name', 'kind', 'origin', 'boundsMin', 'boundsMax')}},
       'neighbours': NBR[:12]}
json.dump(REP, open(os.path.join(OUT, 'centre-panel.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
img = CAP.copy(); dr = ImageDraw.Draw(img); Q = proj(RT.reshape(-1, 3)).reshape(-1, 3, 2)
for q in Q: dr.polygon([tuple(x) for x in q], outline=(255, 210, 0))
for s_ in samples:                                                                     # visible samples that hit the panel face set (the rest of the outline is occluded)
    if s_[2] == pid and s_[3] in set(R): dr.ellipse([s_[0] - 1, s_[1] - 1, s_[0] + 1, s_[1] + 1], fill=(255, 60, 60))
REP['panel']['visibleSamplesOnFaceSet'] = int(sum(1 for s_ in samples if s_[2] == pid and s_[3] in set(R)))
json.dump(REP, open(os.path.join(OUT, 'centre-panel.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
dr.rectangle([X0, Y0, X1, Y1], outline=(0, 200, 255)); img.save(os.path.join(OUT, 'centre-panel-diagram.png'))
print('P3_CENTRE hits', [(h['part'], h['name'], h['slot'], h['samples']) for h in REP['hitsByPartSlot'][:5]]); print('panel', pid, p['name'], slot, md.get('name'), 'tris', len(R), 'polys', len(polys), 'area m2', round(area, 3), 'normal', n[f0].round(3), 'bounds', REP['panel']['faceSet']['boundsShipCm'])
for r in NBR[:10]: print('  NB', r['part'], r['name'], r['minCm'])
