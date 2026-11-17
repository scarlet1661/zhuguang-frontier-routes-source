# ART-K01-01 candidate-hood-surface-p6 (Claude, MAIN588 hood surface): freeze once - the part_02463 FBX (attempt 2) with the appended private slot, the 1024 BC / ORM pair,
# binding (two original + new slot, private MI, rollback), the per-face / per-corner change whitelist, Blender read-back, zone metrics on the CPU frames and on the ordinary
# baseline, the normal-size 720p CPU pair (+ the attempt-1 frame for the record) and the read-only overlap classification (backup).
# Usage: python h6_package.py <attempt-1 build dir> <attempt-2 build dir> <views dir> [--dry]
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF; import k1_fbx
W1, W2, VD = sys.argv[1:4]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-hood-surface-main588.json'); CT = jl(CONP); O = CT['output']; PKG = os.path.join(O['root'], O['candidate']); PRT = CT['parts'][0]; PID = PRT['id']
assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN588'])
R1, R2 = jl(os.path.join(W1, 'build-report.json')), jl(os.path.join(W2, 'build-report.json')); CHK = jl(os.path.join(W2, 'check-blender.json')); OV = jl(os.path.join(W2, 'backup', 'overlap-02464.json'))
assert R1['contract']['sha256'] == R2['contract']['sha256'] == OV['contract']['sha256'] == sha(CONP) and R1['design'] == 'v1' and R2['design'] == 'v2' and CHK['allPass'] and R1['fbx']['sha256'] == R2['fbx']['sha256']
assert sha(os.path.join(W2, *R2['fbx']['file'].split('/'))) == R2['fbx']['sha256'] and all(sha(os.path.join(W2, *R2['textures'][k]['file'].split('/'))) == R2['textures'][k]['sha256'] for k in ('bc', 'orm'))
assert all(v for v in R2['cornerChecks'].values() if isinstance(v, bool)) and all(R2['unchangedChecks'].values()) and len(R2['changedArrays']) == 5 and R2['faceSet']['polygons'] == PRT['allowedSourcePolygons']
for b_ in CT['baselineImages']: assert sha(b_['path']) == b_['sha256']
# ---- zone metrics on the hood pixels (first-hit id map of the same camera)
Z = np.load(os.path.join(VD, 'H6_before_ids.npz')); NAMES = json.load(open(os.path.join(VD, 'H6_before_ids-names.json'))); PA, FA = Z['part'], Z['face']; x0, y0, x1, y1 = (int(v) for v in Z['box'])
rgb = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float); lum = lambda a: a @ np.array([0.299, 0.587, 0.114])
FR = {'before': rgb(os.path.join(VD, 'H6_before_front587.png')), 'attempt1': rgb(os.path.join(VD, 'H6_after1_front587.png')), 'attempt2': rgb(os.path.join(VD, 'H6_after2_front587.png'))}; CAP = rgb(CT['baselineImages'][0]['path'])
hood = np.zeros((720, 1280), bool); hood[y0:y1, x0:x1] = (PA == NAMES.index(PID)) & np.isin(FA, PRT['allowedSourcePolygons']); assert hood.sum() > 1000
def st(a, mk): return {'pixels': int(mk.sum()), 'meanLuminance': round(float(lum(a)[mk].mean()), 1), 'meanRGB': a[mk].mean(0).round(1).tolist()}
def split(a):                                                                            # the two zones of an attempt by its own luminance (midpoint of the 15th / 85th percentile on the hood)
    la = lum(a)[hood]; thr = (np.percentile(la, 15) + np.percentile(la, 85)) / 2; return hood & (lum(a) > thr), hood & (lum(a) <= thr), round(float(thr), 1)
zones = {}
for k in ('attempt1', 'attempt2'):
    lightm, darkm, thr = split(FR[k]); zones[k] = {'splitLuminance': thr, 'lightZone': {'before': st(FR['before'], lightm), 'after': st(FR[k], lightm)}, 'darkZone': {'before': st(FR['before'], darkm), 'after': st(FR[k], darkm)},
                                                   'whole': {'before': st(FR['before'], hood), 'after': st(FR[k], hood)}, 'restOfFrameMeanAbsLuminanceDifference': round(float(np.abs(lum(FR[k]) - lum(FR['before']))[~hood].mean()), 4)}
LZ, DZ, _ = split(FR['attempt2']); ys, xs = np.where(DZ)
mm = k1_fbx.batch_models([s['path'] for s in CT['sources'] if s['path'].endswith('batch_013.fbx')][0], {PID})[PID]; V = mm['V'] * np.array([100.0, -100.0, 100.0]) + np.array(PRT['originCm']); T = V[mm['corners']].reshape(-1, 3, 3)[PRT['allowedSourcePolygons']]
nP = np.array(R2['faceSet']['flatPlate']['normalShip']); SEAT = np.array([725.0, 0.0, 187.0]); side = float((SEAT - T.reshape(-1, 3)).dot(nP).max())
MET = {'schema': 'h6-metrics/1', 'view': 'MAIN584 ordinary approach pose (contract cameras[0]), 1280 x 720 CPU frames', 'rule': 'pixels whose first hit is one of the 115 hood faces (per-pixel ray-cast id map, same camera); zones split by the attempt frame luminance',
       'hoodPixels': int(hood.sum()), 'hoodShareOfFrame': round(float(hood.sum()) / hood.size, 5), 'hoodBox720': [int(np.where(hood)[1].min()), int(np.where(hood)[0].min()), int(np.where(hood)[1].max()) + 1, int(np.where(hood)[0].max()) + 1],
       'delivered': 'attempt2', 'zones': zones, 'darkFieldBox720': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], 'darkFieldSizePx': [int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)],
       'ordinaryCaptureSamePixels': dict(st(CAP, hood), image={'path': rel(CT['baselineImages'][0]['path']), 'sha256': CT['baselineImages'][0]['sha256']}, luminanceStd=round(float(lum(CAP)[hood].std()), 1)),
       'cpuToOrdinary': {'luminanceFactor': round(float(lum(CAP)[hood].mean() / lum(FR['before'])[hood].mean()), 3), 'note': 'the ordinary capture shows the plate brighter than this CPU scene; with the same factor the dark field would sit near %d and the border near %d in the client (an estimate, not a capture)' % (
           round(zones['attempt2']['darkZone']['after']['meanLuminance'] * lum(CAP)[hood].mean() / lum(FR['before'])[hood].mean()), round(zones['attempt2']['lightZone']['after']['meanLuminance'] * lum(CAP)[hood].mean() / lum(FR['before'])[hood].mean()))},
       'borderMatchesInstalledLook': {'lightZoneBefore': zones['attempt2']['lightZone']['before']['meanLuminance'], 'lightZoneAfter': zones['attempt2']['lightZone']['after']['meanLuminance'], 'note': 'the border is meant to equal the neighbouring installed coating; equal within the CPU scene, the native parity of M_K01_Surface vs the source Industrial material is engineering\'s check'},
       'cabinSeat': {'seatShipCm': SEAT.tolist(), 'maxSignedDistanceOfSeatAbovePlatePlaneCm': round(side, 1), 'plateOuterSideFacesAwayFromSeat': bool(side < 0), 'note': 'the seat eye lies behind the plane of the plate for every hood vertex, so the changed outer side cannot be seen from the seat at any yaw; no cabin view was rendered'},
       'reading': 'Attempt 2: the hood reads as a broad dark matte field with a wide light border at the normal whole-ship size (dark field about %d x %d px of the 720 frame). The border keeps the installed tone; the rest of the frame differs only by render noise.' % (int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)),
       'cpuCaveats': ['ship only (no mother rock, no site), site sun rotated into the ship frame, a broad fill from the rock side; not the client lighting', 'glass shows as light opaque panels and the boarding stairs are present in the CPU scene; identical in all frames',
                      'the source slots use the rebuilt M_Industrial maths, the candidate slot the BC / ORM candidate material of k1_mat.py: roughness response and exact tone in the client can differ', 'roughness difference shows mainly near the specular direction; at this pose it reads mostly as the tone step']}
json.dump(MET, open(os.path.join(W2, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
if '--dry' in sys.argv: print('DRY', json.dumps({k: MET[k] for k in ('hoodPixels', 'hoodBox720', 'zones', 'darkFieldSizePx', 'ordinaryCaptureSamePixels', 'cpuToOrdinary', 'cabinSeat')}, ensure_ascii=False)); sys.exit(0)       # metrics only, nothing frozen
bind = {'schema': 'h6-binding/1', 'task': 'MAIN588 hood surface', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'part': PID, 'source': {'path': R2['batch']['path'], 'sha256': R2['batch']['sha256'], 'model': PID}, 'native': {'path': rel(PRT['native']['path']), 'sha256': PRT['native']['sha256']},
        'fbx': R2['fbx']['file'], 'fbxSha256': R2['fbx']['sha256'], 'import': 'single LOD, import normals (keep), tangents from UV0 (MikkTSpace recompute or the FBX ones), keep slot names / order, no collision or material creation',
        'slots': [{'index': 0, 'slot': 'mat_0239', 'material': 'unchanged (installed MI_mat_0239)'}, {'index': 1, 'slot': 'mat_0237', 'material': 'unchanged (installed MI_mat_0237)'}, {'index': 2, 'slot': R2['fbx']['newSlot']['name'], 'material': 'MI_K01Hood588 (private, new)'}],
        'privateInstance': {'MI_K01Hood588': {'parent': '/Game/Exterior408/Materials/M_K01_Surface', 'BaseColor': 'T_K01Hood588_BC', 'ORM': 'T_K01Hood588_ORM', 'MetallicScale': 1, 'RoughnessScale': 1, 'normal': None, 'emission': None, 'privateParentNeeded': False}},
        'textures': {'T_K01Hood588_BC': {'file': R2['textures']['bc']['file'], 'sha256': R2['textures']['bc']['sha256'], 'settings': R2['textures']['bc']['settings']}, 'T_K01Hood588_ORM': {'file': R2['textures']['orm']['file'], 'sha256': R2['textures']['orm']['sha256'], 'settings': R2['textures']['orm']['settings']}},
        'faces': {'count': 115, 'polygons': R2['faceSet']['polygons'], 'rule': 'source polygons 303-417 move from slot 0 (mat_0239) to slot 2; the other 1107 faces keep their slot'},
        'budget': {'addedTriangles': 0, 'textures': 2, 'textureSize': 1024, 'normalMap': False, 'privateMI': 1, 'privateParent': 0},
        'rollback': 'point the component back to /Game/Wayfarer/Meshes/batch_013_part_02463 (native %s) with its two slots; delete the private mesh, MI_K01Hood588 and T_K01Hood588_*; no shared asset is touched' % PRT['native']['sha256'][:12]}
json.dump(bind, open(os.path.join(W2, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
cmap = {'schema': 'h6-change-map/1', 'part': PID, 'triangles': R2['fbx']['triangles'], 'changedFaces': {'polygons': R2['faceSet']['polygons'], 'count': 115, 'slotBefore': 'mat_0239 (index 0)', 'slotAfter': '%s (index 2)' % R2['fbx']['newSlot']['name'], 'cornersWithNewUv0AndTangents': R2['cornerChecks']['selectedCorners']},
        'unchangedFaces': {'count': R2['cornerChecks']['unselectedFaces'], 'checks': {k: v for k, v in R2['cornerChecks'].items() if k.startswith('unselected') or k == 'uvTablePrefixIdentical'}},
        'changedArraysOnly': R2['changedArrays'], 'arrays': R2['arrays'], 'unchangedChecks': R2['unchangedChecks'], 'faceSet': {k: v for k, v in R2['faceSet'].items() if k != 'polygons'}, 'uv0': R2['uv0'], 'blenderReadBack': CHK['checks'],
        'attempt1': {'fbxSha256': R1['fbx']['sha256'], 'note': 'same FBX in both attempts; only the two textures differ', 'textures': {k: R1['textures'][k]['sha256'] for k in ('bc', 'orm')}, 'design': R1['designValues'], 'delivered': False}}
json.dump(cmap, open(os.path.join(W2, 'change-map.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {R2['fbx']['file']: os.path.join(W2, *R2['fbx']['file'].split('/')), R2['textures']['bc']['file']: os.path.join(W2, *R2['textures']['bc']['file'].split('/')), R2['textures']['orm']['file']: os.path.join(W2, *R2['textures']['orm']['file'].split('/')),
         'binding.json': os.path.join(W2, 'binding.json'), 'change-map.json': os.path.join(W2, 'change-map.json'), 'reports/build-report.json': os.path.join(W2, 'build-report.json'), 'reports/attempt1-build-report.json': os.path.join(W1, 'build-report.json'),
         'reports/check-blender.json': os.path.join(W2, 'check-blender.json'), 'reports/metrics.json': os.path.join(W2, 'metrics.json'), 'reports/render-log-before.json': os.path.join(VD, 'H6_before-log.json'), 'reports/render-log-after.json': os.path.join(VD, 'H6_after2-log.json'),
         'views/H6_before_720.png': os.path.join(VD, 'H6_before_front587.png'), 'views/H6_after_720.png': os.path.join(VD, 'H6_after2_front587.png'), 'views/H6_attempt1_720.png': os.path.join(VD, 'H6_after1_front587.png'), 'backup/overlap-02464.json': os.path.join(W2, 'backup', 'overlap-02464.json')}
SRC = ['h6_build.py', 'h6_scene.py', 'h6_views.json', 'h6_check_bl.py', 'h6_overlap.py', 'h6_package.py', 'k1_fbx.py', 'k1_mat.py', 'k6_fbxio.py', 'w6_freeze.py', 'h6_README_hood_surface.md']
assert sorted(os.listdir(HERE)) == sorted(SRC), sorted(os.listdir(HERE))
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-K01-01-exterior-refinement-v1/candidate-hood-surface-p6', 'task': 'MAIN588 (Claude): K-01 hood (part_02463 polygons 303-417) - appended private slot, UV0, 1024 BC / ORM; read-only overlap classification', 'attempts': '2 of 2 used, attempt 2 delivered',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-K01-01-exterior-refinement-v1/source-hood-surface-p6',
       'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'metrics': MET, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'h6_README_hood_surface.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
