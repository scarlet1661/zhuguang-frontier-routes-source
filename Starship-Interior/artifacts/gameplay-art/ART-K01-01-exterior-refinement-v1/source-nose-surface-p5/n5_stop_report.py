# ART-K01-01 nose surface (Claude, MAIN587): evidence for the STOP BEFORE PACKAGING report. Nothing here is a candidate asset. From the two attempt builds
# (n5_build.py v1 / v2), the three 720p CPU frames and the per-pixel first-hit id maps of n5_scene.py it writes into <source dir>/stop-evidence:
#   stop-report.json        - what of the allowed list is really seen at the ordinary approach pose, why the light corner panels cannot be changed inside the allowed
#                             list (flat continuation outside it), and the before / attempt-1 / attempt-2 numbers of the dark edging pieces that were tried;
#   window-frame-table.json - backup item, read only: ownership (part / slot) of the outer window frame, seal and glass next to the three nose parts, where they are
#                             seen in the existing ordinary frame, measured mesh gaps to the nose parts, and whether a join defect is evidenced;
#   N5_*_720.png            - the three normal-size whole-ship CPU frames (copies).
# Usage: python n5_stop_report.py <views dir> <attempt-1 build dir> <attempt-2 build dir>
import sys, os, json, hashlib, math, shutil
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k1_fbx
VD, W1, W2 = sys.argv[1:4]; OUT = os.path.join(HERE, 'stop-evidence'); os.makedirs(OUT, exist_ok=True)
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-nose-surface-main587.json'); CT = jl(CONP); MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}; MATN = {m['id']: m['name'] for m in MAN['materials']}
for b_ in CT['baselineImages']: assert sha(b_['path']) == b_['sha256']
R1, R2 = jl(os.path.join(W1, 'build-report.json')), jl(os.path.join(W2, 'build-report.json')); assert R1['contract']['sha256'] == R2['contract']['sha256'] == sha(CONP) and R1['design'] == 'v1' and R2['design'] == 'v2'
BATCH = [s['path'] for s in CT['sources'] if s['path'].endswith('batch_013.fbx')][0]; NOSE = [p['id'] for p in CT['parts']]; MM = k1_fbx.batch_models(BATCH, set(NOSE))
Z = np.load(os.path.join(VD, 'N5_before_ids.npz')); NAMES = json.load(open(os.path.join(VD, 'N5_before_ids-names.json'))); PA, FA = Z['part'], Z['face']; x0, y0, x1, y1 = (int(v) for v in Z['box'])
IDSAME = {}
for t in ('N5_after1', 'N5_after2'):                                                      # same geometry in every state: the id maps must agree (object order in the scene may differ, so compare by name)
    Zt = np.load(os.path.join(VD, t + '_ids.npz')); nt = json.load(open(os.path.join(VD, t + '_ids-names.json'))); A_ = np.array(NAMES)[PA]; B_ = np.array(nt)[Zt['part']]
    pairs = {}
    for a, b in zip(A_[A_ != B_].tolist(), B_[A_ != B_].tolist()): k = ' / '.join(sorted((a, b))); pairs[k] = pairs.get(k, 0) + 1
    IDSAME[t] = {'samePartShare': round(float((A_ == B_).mean()), 6), 'samePolygonShare': round(float((Zt['face'] == FA)[A_ == B_].mean()), 6), 'differingPixelsByPartPair': dict(sorted(pairs.items(), key=lambda kv: -kv[1])[:4]),
                 'note': 'where two parts have coincident surfaces the first hit can fall on either; the object order differs between the states'}
    assert IDSAME[t]['samePartShare'] > 0.99 and IDSAME[t]['samePolygonShare'] > 0.999, IDSAME
FR = {k: np.asarray(Image.open(os.path.join(VD, f)).convert('RGB')).astype(float) for k, f in (('before', 'N5_before_front587.png'), ('attempt1', 'N5_after1_front587.png'), ('attempt2', 'N5_after2_front587.png'))}
CAP = np.asarray(Image.open(CT['baselineImages'][0]['path']).convert('RGB')).astype(float); lum = lambda a: a @ np.array([0.299, 0.587, 0.114]); crop = lambda a: a[y0:y1, x0:x1]
pm = lambda pid: (PA == NAMES.index(pid)) if pid in NAMES else np.zeros(PA.shape, bool); FRAME = 1280 * 720
# ---- 1. what of the allowed list is seen
seen = {}; allowed_mask = np.zeros(PA.shape, bool); light_mask = np.zeros(PA.shape, bool)
for prt in CT['parts']:
    pid = prt['id']; mat = MM[pid]['mat']; al = np.zeros(len(mat), bool); al[prt['allowedSourcePolygons']] = True; fa = np.clip(FA, 0, len(mat) - 1); m = pm(pid); e = {'visiblePixels': int(m.sum()), 'allowedVisiblePixels': int((m & al[fa]).sum()), 'bySlot': {}}
    for si, sl in enumerate(MM[pid]['slots']):
        k = m & al[fa] & (mat[fa] == si)
        if k.sum(): e['bySlot'][sl] = {'material': MATN[sl], 'allowedFaces': int((al & (mat == si)).sum()), 'visiblePixels': int(k.sum()), 'ordinaryCaptureLuminance': round(float(lum(crop(CAP))[k].mean()), 1), 'cpuBeforeLuminance': round(float(lum(crop(FR['before']))[k].mean()), 1)}
        if sl == 'mat_0239': light_mask |= k
    allowed_mask |= m & al[fa]; seen[pid] = e
# ---- 2. the light corner panels: flat continuation outside the allowed list
cont = {}
for prt in CT['parts']:
    pid = prt['id']; mm = MM[pid]; V = mm['V'] * np.array([100.0, -100.0, 100.0]) + np.array(prt['originCm']); T = V[mm['corners']].reshape(-1, 3, 3); mat = mm['mat']; al = np.zeros(len(mat), bool); al[prt['allowedSourcePolygons']] = True
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); AR = 0.5 * np.linalg.norm(fn, axis=1); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    WK = {}; WV = np.array([WK.setdefault(tuple(np.round(p, 2)), len(WK)) for p in V]); CW = WV[mm['corners'].reshape(-1, 3)]; e2f = {}
    for f in range(len(T)):
        for j in range(3): e2f.setdefault(tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3])))), []).append(f)
    li = mm['slots'].index('mat_0239'); flat = lambda f, h: abs(float(fn[f] @ fn[h])) > math.cos(math.radians(20))
    start = sorted({h for f in np.where(al & (mat == li))[0] for j in range(3) for h in e2f[tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3]))))] if not al[h] and mat[h] == li and flat(f, h)})
    if not start: continue
    grp = set(start); st = list(start)
    while st:
        f = st.pop()
        for j in range(3):
            for h in e2f[tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3]))))]:
                if h not in grp and not al[h] and mat[h] == li and flat(f, h): grp.add(h); st.append(h)
    grp = sorted(grp); P = T[grp].reshape(-1, 3)
    cont[pid] = {'allowedLightFaces': int((al & (mat == li)).sum()), 'allowedLightAreaM2': round(float(AR[al & (mat == li)].sum() / 1e4), 3), 'outsideFacesTouchingAcrossAFlatEdge': len(start), 'sameFlatSurfaceOutsideAllowed': {'faces': len(grp), 'polygons': grp, 'areaM2': round(float(AR[grp].sum() / 1e4), 3), 'boundsShipCm': [P.min(0).round(1).tolist(), P.max(0).round(1).tolist()],
                 'cornersAboveZ135': int((T[grp][..., 2] > 135).any(1).sum()), 'cornersBehindX920': int((T[grp][..., 0] < 920).any(1).sum())}}
# ---- 3. the dark edging pieces that were tried
tried = {}
for role in ('trim', 'field'):
    mk = np.zeros(PA.shape, bool)
    for pid, p in R1['parts'].items():
        assert p['selectedPolygons'] == R2['parts'][pid]['selectedPolygons']
        if p['role'] == role: sel = np.zeros(p['triangles'], bool); sel[p['selectedPolygons']] = True; mk |= pm(pid) & sel[np.clip(FA, 0, p['triangles'] - 1)]
    ys, xs = np.where(mk); tried[role] = {'parts': [pid for pid, p in R1['parts'].items() if p['role'] == role], 'faces': sum(p['newSlot']['faces'] for p in R1['parts'].values() if p['role'] == role), 'visiblePixels': int(mk.sum()), 'shareOfFrame': round(float(mk.sum()) / FRAME, 5),
                   'heightInPixels': {'box': [int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max()) + x0 + 1, int(ys.max()) + y0 + 1], 'medianColumnRun': float(np.median(mk.sum(0)[mk.sum(0) > 0]))},
                   'ordinaryCaptureLuminance': round(float(lum(crop(CAP))[mk].mean()), 1), 'cpuLuminance': {k: round(float(lum(crop(a))[mk].mean()), 1) for k, a in FR.items()}, 'design': {'attempt1': R1['designValues'][role], 'attempt2': R2['designValues'][role]}}
    tried[role]['mask'] = mk
allm = np.zeros((720, 1280), bool); allm[y0:y1, x0:x1] = tried['trim']['mask'] | tried['field']['mask']
diffs = {k: {'insideChangedPixels': round(float(np.abs(lum(FR[k]) - lum(FR['before']))[allm].mean()), 2), 'restOfFrame': round(float(np.abs(lum(FR[k]) - lum(FR['before']))[~allm].mean()), 3)} for k in ('attempt1', 'attempt2')}
for r_ in tried.values(): del r_['mask']
tot_allowed = int(allowed_mask.sum()); tot_tried = int(allm.sum())
REP = {'schema': 'n5-stop-report/1', 'task': 'MAIN587', 'status': 'stopped before packaging: two meaningful tries, no normal-distance gain; no candidate directory was created', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
       'view': 'MAIN584 ordinary approach pose (contract cameras[0]), 1280 x 720; id map = one first-hit ray per pixel in the CPU ship scene (geometry only)', 'baseline': {'path': rel(CT['baselineImages'][0]['path']), 'sha256': CT['baselineImages'][0]['sha256']},
       'allowedListAtThisView': {'allowedFaces': sum(p['allowedMaximumTriangles'] for p in CT['parts']), 'visiblePixels': tot_allowed, 'shareOfFrame': round(tot_allowed / FRAME, 5), 'lightFacesVisiblePixels': int(light_mask.sum()), 'darkFacesVisiblePixels': tot_allowed - int(light_mask.sum()), 'perPart': seen,
                                 'note': 'the large light hood below the windshield and the dark plate with the name are other parts (part_02463), not in the allowed list'},
       'lightCornerPanels': {'finding': 'the allowed light faces are the two corner panels left and right of the hood. Their flat surface continues outside the allowed list (triangles with a corner above z = 135 cm), so a different material on the allowed faces would end on a ragged triangle edge inside one flat panel instead of at a physical join. They were therefore left untouched.',
                             'perPart': cont, 'missingBoundary': 'to treat the corner panels as whole physical pieces the list would have to include the faces in sameFlatSurfaceOutsideAllowed (up to z = 145 cm); whether that is compatible with the cabin-rim protection is engineering\'s call - not changed here'},
       'triedPieces': {'what': 'the closed dark edging pieces only (299 of the 638 allowed faces): trim = the narrow strips under the corner panels, field = the lower chin corner pieces; appended slot mat_k01nose, UV0 / tangents of those faces, one 1024 BC / ORM pair',
                       'visiblePixels': tot_tried, 'shareOfFrame': round(tot_tried / FRAME, 5), 'roles': tried, 'meanAbsLuminanceChange': diffs,
                       'attemptBuilds': {'attempt1': {p: v['sha256'] for p, v in R1['parts'].items()}, 'attempt2': {p: v['sha256'] for p, v in R2['parts'].items()}, 'note': 'work files only, not delivered'}},
       'judgement': {'attempt1': 'satin metal strips + quiet dark coated chin corners: at the normal whole-ship size the frame is indistinguishable from the installed state (the strips even read slightly darker in the dark sky).',
                     'attempt2': 'mid-grey coated strips (the tone accepted on the stern border): the only visible change is a narrow strip a few pixels high under each corner panel (see roles.trim.heightInPixels); it softens the edge between the light panel and the dark edging instead of strengthening it.',
                     'coincidentSurfaces': 'part of the tried strips (part_02461) and chin pieces (part_02460) coincides with faces of part_02464 (see idMapAgreementWithBefore): a new material on one of two coincident surfaces could flicker against the other in the client, a further reason not to change them',
                     'conclusion': 'no clear normal-distance gain in either try; per the contract no third version and no package. The installed nose stays as it is.'},
       'cpuCaveats': ['ship only (no mother rock, no site), site sun rotated into the ship frame, a broad fill from the rock side; not the client lighting', 'glass shows as light opaque panels and the boarding stairs are present in the CPU scene; both are outside the nose and identical in all three frames',
                      'CPU / ordinary luminance differs per piece (see ordinaryCaptureLuminance vs cpuLuminance.before); only the relative change between frames was judged'],
       'idMapAgreementWithBefore': IDSAME, 'frames': {'before': 'N5_before_720.png', 'attempt1': 'N5_attempt1_720.png', 'attempt2': 'N5_attempt2_720.png'}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
json.dump(REP, open(os.path.join(OUT, 'stop-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, f in (('N5_before_720.png', 'N5_before_front587.png'), ('N5_attempt1_720.png', 'N5_after1_front587.png'), ('N5_attempt2_720.png', 'N5_after2_front587.png')): shutil.copyfile(os.path.join(VD, f), os.path.join(OUT, k))
# ---- backup: outer window frame / seal / glass next to the nose parts (read only)
OTH = ['part_01838', 'part_01839', 'part_01821', 'part_01822', 'part_01823']; byf = {}
for i in NOSE + OTH: byf.setdefault(PARTS[i]['fbx'], set()).add(i)
PTS = {}; WB = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]])
for fb, st in byf.items():
    mm = k1_fbx.batch_models(os.path.join(LAB, 'SourceData', 'FBX', fb), st)
    for i in st: V = mm[i]['V'] * np.array([100.0, -100.0, 100.0]) + np.array(PARTS[i]['origin']); assert np.all(mm[i]['sizes'] == 3); T = V[mm[i]['corners']].reshape(-1, 3, 3); PTS[i] = (T[:, None] * WB[None, :, :, None]).sum(2).reshape(-1, 3)
def touch(a, b): A, B_ = pm(a), pm(b); return int((A[:, :-1] & B_[:, 1:]).sum() + (B_[:, :-1] & A[:, 1:]).sum() + (A[:-1] & B_[1:]).sum() + (B_[:-1] & A[1:]).sum())
rows = []
for b in OTH:
    m = pm(b); ys, xs = np.where(m); gaps = {}
    for a in NOSE:
        d = np.concatenate([np.linalg.norm(PTS[a][k:k + 2000, None] - PTS[b][None], axis=2).min(1) for k in range(0, len(PTS[a]), 2000)])
        gaps[a] = {'minSampleDistanceCm': round(float(d.min()), 2), 'samplesWithin1Cm': int((d < 1.0).sum()), 'touchingPixelPairsInFrame': touch(a, b)}
    rows.append({'component': PARTS[b].get('name'), 'part': b, 'fbx': PARTS[b]['fbx'], 'slots': [{'slot': s, 'material': MATN.get(s)} for s in PARTS[b]['slots']], 'visiblePixels720': int(m.sum()), 'frameBox720': [int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max()) + x0 + 1, int(ys.max()) + y0 + 1] if m.sum() else None, 'toNoseParts': gaps})
TAB = {'schema': 'n5-window-frame-table/1', 'task': 'MAIN587 backup (read-only)', 'view': REP['view'], 'images': [{'height': b_['height'], 'path': rel(b_['path']), 'sha256': b_['sha256']} for b_ in CT['baselineImages']],
       'method': 'ownership from import-manifest.json; visible pixels and touching pixel pairs from the per-pixel first-hit id map (geometry only, no image render); gaps = nearest distance between points sampled on the source triangles (corners, edge midpoints, centroid) in ship cm; the two existing ordinary frames were then looked at where these parts meet. Bounding boxes are not used as evidence.',
       'noseParts': [{'part': a, 'component': PARTS[a].get('name'), 'slots': [{'slot': s, 'material': MATN.get(s)} for s in PARTS[a]['slots']], 'visiblePixels720': int(pm(a).sum())} for a in NOSE], 'rows': rows,
       'reading': ['The light outer window frame is part_01838 (Finish_canopy_inner, mat_0202); the thin seal is part_01839 (mat_0203). The window surround facets above the allowed list belong to part_02462 / part_02460 themselves.',
                   'part_01838 meets part_02460 and part_02462 with zero measured gap along a long contact; part_01839 meets part_02460 the same way. The three glass panes sit inside the frame, 1.7 to 5 cm from the nose parts, and do not meet them directly.',
                   'In the existing ordinary 720 and 1080 frames the frame-to-nose joins read as closed edges: no background, interior or dark slit shows between them.'],
       'joinDefectEvidenced': 'none', 'limits': ['one fixed pose', 'sampled distances, not exact mesh-to-mesh distances'], 'flags': {'newResources': False, 'imageRendered': False}}
json.dump(TAB, open(os.path.join(OUT, 'window-frame-table.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('N5_STOP', json.dumps({'allowedVisible': tot_allowed, 'light': int(light_mask.sum()), 'triedVisible': tot_tried, 'roles': {k: {a: v[a] for a in ('faces', 'visiblePixels', 'ordinaryCaptureLuminance', 'cpuLuminance')} | {'box': v['heightInPixels']} for k, v in tried.items()}, 'diffs': diffs}, ensure_ascii=False))
print(json.dumps({k: {a: v[a] for a in ('allowedLightFaces', 'allowedLightAreaM2', 'outsideFacesTouchingAcrossAFlatEdge')} | {'outside': {a: v['sameFlatSurfaceOutsideAllowed'][a] for a in ('faces', 'areaM2', 'boundsShipCm', 'cornersAboveZ135', 'cornersBehindX920')}} for k, v in cont.items()}, ensure_ascii=False))
print(json.dumps([{'part': r['part'], 'px': r['visiblePixels720'], 'gaps': {a: g['minSampleDistanceCm'] for a, g in r['toNoseParts'].items()}} for r in rows]))
