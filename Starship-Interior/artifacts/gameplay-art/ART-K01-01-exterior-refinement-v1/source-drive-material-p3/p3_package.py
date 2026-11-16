# ART-K01-01 candidate-drive-material-p3 (Claude, MAIN577 drive material): freeze once - the two standalone casing FBX (attempt 2), the shared 1024 BC / ORM atlas,
# per-slot private bindings + rollback table, the array difference whitelist (build report), Blender read-back, the rear 720p CPU pair (+ attempt-1 frame for the
# record) and the read-only centre-panel backup (table + scope diagram).
# Usage: python p3_package.py <attempt-1 work dir> <attempt-2 work dir> <before png>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
W1, W2, BEFORE = sys.argv[1:4]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-drive-material-main577.json'); CT = jl(CONP); O = CT['output']; PKG = os.path.join(O['root'], O['candidate']); MAIN = CT['main']
assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577', '## MAIN578'])
R1, R2 = jl(os.path.join(W1, 'build-report.json')), jl(os.path.join(W2, 'build-report.json')); CHK = jl(os.path.join(W2, 'check-blender.json')); CP = jl(os.path.join(W2, 'backup', 'centre-panel.json'))
assert R2['design'] == 'v2' and R1['design'] == 'v1' and R2['contract']['sha256'] == sha(CONP) and CHK['allPass']
for pid, p in R2['parts'].items(): assert sha(os.path.join(W2, *p['fbx'].split('/'))) == p['sha256'] and p['uv0']['degenerateTangentTriangles'] == 0 and set(p['changedArrays']) <= {'LayerElementUV[UVMap].UV', 'LayerElementUV[UVMap].UVIndex', 'LayerElementTangent[UVMap].Tangents', 'LayerElementBinormal[UVMap].Binormals'}
img = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(int); b = img(BEFORE); a1 = img(os.path.join(W1, 'views', 'K01DM_after_engRear.png')); a2 = img(os.path.join(W2, 'views', 'K01DM_after2_engRear.png'))
px = lambda a: int((np.abs(a - b).max(2) > 6).sum())
MET = {'schema': 'p3-metrics/1', 'view': 'engRear = contract cameras.rear (eye / target / FOV 64 verbatim), whole ship, CPU Cycles 1280 x 720, 64 samples, k6 lights, AgX, exposure 0, same in all frames',
       'before': 'MAIN577 r7 visual assembly in the CPU scene: installed MAIN416 base + the engineering-corrected large-panel part_02484 + MAIN550 identity page; casings on their shared source slots',
       'pixelsChangedOver6': {'attempt1 (v1)': px(a1), 'attempt2 (v2, delivered)': px(a2)},
       'reading': 'before: the aft cone and end face read as one broad light-grey ring; after: a steel end ring around the nozzle, a dark heat-darkened steel band (hot -> cool gradient) and the slate coated barrel read as three materials at full 720p size; attempt 1 made the heat band near-black (could read as a void), attempt 2 keeps it as warm dark steel with a soft sheen',
       'caveat': 'the CPU before renders mat_0243 from its manifest scalars (white, metallic 1, roughness 1) without the in-game tex_007 / MetallicGlossMap, so the r7 ordinary capture, not this frame, is the true baseline; ordinary 720 / 1080 client captures decide',
       'decision': 'two attempts used; attempt 2 delivered'}
json.dump(MET, open(os.path.join(W2, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
binding = {'schema': 'p3-binding/1', 'task': 'MAIN577 drive material', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'import': MAIN['importSettings'], 'parent': '/Game/Exterior408/Materials/M_K01_Surface',
           'textures': {'T_K01Drive_BC': {'file': 'textures/T_K01Drive_BC.png', 'sha256': R2['textures']['bc']['sha256'], 'size': [1024, 1024], 'settings': MAIN['textureConvention']['BaseColor']},
                        'T_K01Drive_ORM': {'file': 'textures/T_K01Drive_ORM.png', 'sha256': R2['textures']['orm']['sha256'], 'size': [1024, 1024], 'settings': MAIN['textureConvention']['ORM']}},
           'privateInstances': {mi: {'parent': '/Game/Exterior408/Materials/M_K01_Surface', 'BaseColor': 'T_K01Drive_BC', 'ORM': 'T_K01Drive_ORM', 'MetallicScale': 1.0, 'RoughnessScale': 1.0, 'normal': None, 'emission': None} for mi in ('MI_K01DriveCoat', 'MI_K01DriveTrim', 'MI_K01DriveHeat')},
           'parts': {}}
for M in CT['meshes']:
    pid = M['id']; p = R2['parts'][pid]
    binding['parts'][pid] = {'name': M['name'], 'fbx': p['fbx'], 'fbxSha256': p['sha256'], 'sourceBatch': {'path': rel(R2['batch']['path']) if os.path.isabs(R2['batch']['path']) else R2['batch']['path'], 'sha256': R2['batch']['sha256']},
                             'isolatedAsset': '/Game/Wayfarer/Inspection577/K01DriveMaterials/Meshes/' + pid, 'slots': [{'index': i, 'slot': s, 'privateInstance': p['slotBinding'][s], 'replacesShared': '/Game/Wayfarer/Materials/Instances/MI_' + s} for i, s in enumerate(p['slots'])],
                             'rolesBySlot': p['rolesBySlot'], 'rollback': {'nativeAsset': M['nativeAsset'], 'nativeUassetSha256': M['native']['sha256'], 'restore': 'point the part back to %s with the three shared instances MI_mat_0240 / MI_mat_0238 / MI_mat_0243 (both untouched)' % M['nativeAsset']}}
json.dump(binding, open(os.path.join(W2, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
V = lambda w, f: os.path.join(w, 'views', f)
files = {'binding.json': os.path.join(W2, 'binding.json'), 'textures/T_K01Drive_BC.png': os.path.join(W2, 'textures', 'T_K01Drive_BC.png'), 'textures/T_K01Drive_ORM.png': os.path.join(W2, 'textures', 'T_K01Drive_ORM.png'),
         'reports/build-report.json': os.path.join(W2, 'build-report.json'), 'reports/attempt1-build-report.json': os.path.join(W1, 'build-report.json'), 'reports/check-blender.json': os.path.join(W2, 'check-blender.json'), 'reports/metrics.json': os.path.join(W2, 'metrics.json'),
         'views/K01DM_engRear_before_720.png': BEFORE, 'views/K01DM_engRear_after_720.png': V(W2, 'K01DM_after2_engRear.png'), 'views/K01DM_engRear_attempt1_after_720.png': V(W1, 'K01DM_after_engRear.png'),
         'backup/centre-panel.json': os.path.join(W2, 'backup', 'centre-panel.json'), 'backup/centre-panel-diagram.png': os.path.join(W2, 'backup', 'centre-panel-diagram.png')}
for pid, p in R2['parts'].items(): files[p['fbx']] = os.path.join(W2, *p['fbx'].split('/'))
SRC = ['p3_build.py', 'p3_scene.py', 'p3_check_bl.py', 'p3_centre_panel.py', 'p3_package.py', 'k1_fbx.py', 'k1_mat.py', 'k6_views.json', 'k6_fbxio.py', 'w6_freeze.py', 'p3_README_drive_material.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-K01-01-exterior-refinement-v1/' + O['candidate'], 'task': 'MAIN577 drive material (Claude) + read-only centre-panel backup', 'attempts': '2 of 2 (attempt 2 delivered)', 'artRequestsTop': TOP,
       'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-K01-01-exterior-refinement-v1/' + O['source'], 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': {'meshes': '2 / 2', 'triangles': '3456 (+0)', 'textures': '2 / 2 at 1024', 'privateInstances': '3 / 3'}, 'metrics': MET, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'p3_README_drive_material.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n, MET['pixelsChangedOver6'])
