# ART-WORLD-09 candidate-signs-p0 (Claude, MAIN559 backup): freeze once - binding.json (per instance: variant mesh, per-slot material, rollback), a
# world reading-direction check per instance, then w6_freeze. Usage: python s9_package.py <signs work dir>
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import s9_common as C, w6_freeze as WF
WORK = sys.argv[1]; PKG = os.path.join(HERE, '..', 'candidate-signs-p0'); TOP = WF.guard_top(C.LAB, ['## MAIN559'])
REP = C.jl(os.path.join(WORK, 'build-report.json')); TX = C.jl(os.path.join(WORK, 'textures', 'textures.json')); assert REP['contract'] == C.sha(C.CONTRACT)
ASP = os.path.join(C.LAB, 'Content', 'Station434', 'Data', 'assembly.json'); AS = C.jl(ASP); files = {}
for sid, p in REP['pieces'].items():
    src = os.path.join(WORK, 'fbx', p['variant'] + '.fbx'); assert C.sha(src) == p['sha256']; files['fbx/%s.fbx' % p['variant']] = src
for f in ('T_W09_Signs_BC.png', 'W09_signs.svg', 'textures.json'): files['textures/' + f] = os.path.join(WORK, 'textures', f)
assert C.sha(os.path.join(WORK, 'textures', 'T_W09_Signs_BC.png')) == TX['T_W09_Signs_BC']['sha256']
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('O9S_') and f.endswith('.png')); assert len(views) == 2, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
files['reports/build-report.json'] = os.path.join(WORK, 'build-report.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['s9_common.py', 's9_tex.py', 's9_build.py', 's9_render.py', 's9_package.py', 'k6_fbxio.py', 'w6_freeze.py', 's9_README_signs.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
rows, orient = [], {}
for part in C.CT['backup']['parts']:
    sid = part['id']; p = REP['pieces'][sid]; row = [r for r in AS['pieces'] if r['id'] == sid][0]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T
    face_n = Rm @ np.array([0, -1.0, 0]); view = -face_n; right = np.cross([0, 0, 1.0], view); read = Rm @ np.array([-1.0, 0, 0])            # UE left-handed: viewer right = up x view direction
    orient[sid] = {'text': p['text'], 'faceNormalSite': face_n.round(6).tolist(), 'readingDirectionSite': read.round(6).tolist(), 'viewerRightSite': right.round(6).tolist(), 'readsLeftToRight': bool(np.allclose(read, right)), 'upright': True}
    mi = C.PRE + 'MI_W09_Sign_' + p['variant'].rsplit('_', 1)[1]
    rows.append({'instance': sid, 'text': p['text'], 'row': p['row'], 'assembly': part['assembly'], 'installed': {'ueAsset': part['ueAsset'], 'nativeAsset': part['nativeAsset'], 'sourceFbx': part['sourceFbx']},
                 'candidate': {'fbx': 'fbx/%s.fbx' % p['variant'], 'sha256': p['sha256'], 'suggestedAsset': C.PRE + 'Meshes/' + p['variant'], 'changedProperties': p['changedProperties']},
                 'slots': [{'index': 0, 'slot': 'MI_W05_GreyDark', 'candidate': '/Game/Station434/Materials/MI_W05_GreyDark (installed, unchanged; blade UV0 unchanged)'},
                           {'index': 1, 'slot': 'MI_W05_GreyAccent', 'candidate': mi, 'materialInstance': dict(C.SIGN_MI, path=mi)}],
                 'replace': 'point only this north row at %s (same location / axes); NoCollision as before' % (C.PRE + 'Meshes/' + p['variant']),
                 'rollback': 'point the row back to %s (native sha %s) with MI_W05_GreyDark / MI_W05_GreyAccent' % (part['ueAsset'], part['nativeAsset']['sha256'][:12])})
assert all(o['readsLeftToRight'] for o in orient.values())
binding = {'schema': 's9-binding/1', 'task': 'MAIN559 backup (independent of candidate-main-p0)', 'contract': {'path': C.rel(C.CONTRACT), 'sha256': C.sha(C.CONTRACT)}, 'atlas': {'file': 'textures/T_W09_Signs_BC.png', 'sha256': TX['T_W09_Signs_BC']['sha256'], 'import': 'sRGB on, Default (BC1), 512 x 256'},
           'rule': 'each instance has its own UV0 variant (its row) and its own private MI; nothing shared is written; the three can be installed or rolled back one by one', 'rows': rows, 'orientation': orient}
C.jd(binding, os.path.join(WORK, 'binding.json')); files['binding.json'] = os.path.join(WORK, 'binding.json')
man = {'package': 'ART-WORLD-09-outer-hub-interior-v1/candidate-signs-p0', 'task': 'MAIN559 backup (Claude), independent', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': C.sha(os.path.join(C.LAB, 'Docs', 'ArtRequests.md')),
       'contract': binding['contract'], 'sourceDirectory': 'ART-WORLD-09-outer-hub-interior-v1/source-signs-p0', 'sourceSha256': {f: C.sha(os.path.join(HERE, f)) for f in SRC},
       'cost': {'newTriangles': 0, 'newTextures': 1, 'atlas': [512, 256], 'approxMiBWithMips': TX['T_W09_Signs_BC']['approxMiBWithMips'], 'privateSignMI': 3, 'emissive': False},
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 's9_README_signs.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n, {k: v['readsLeftToRight'] for k, v in orient.items()})
