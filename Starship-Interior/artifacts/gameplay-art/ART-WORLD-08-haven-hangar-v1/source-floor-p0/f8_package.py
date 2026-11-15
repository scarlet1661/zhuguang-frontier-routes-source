# ART-WORLD-08 candidate-floor-p0 (Claude, MAIN556 backup): freeze the independent floor item once - binding.json (replace / bind / rollback),
# cost.json, then w6_freeze copies FBX / textures / views / reports / editable source into candidate-floor-p0 and verifies SHA256SUMS.
# Usage: python f8_package.py <floor work dir> <wall work dir (for the shared scene.json)>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK, WALLWORK = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); PKG = os.path.join(HERE, '..', 'candidate-floor-p0')
TOP = WF.guard_top(LAB, ['## MAIN557 · 等待制作期间修正桌面版本识别', '## MAIN556'])        # MAIN557 = engineering-only; says Claude continues MAIN556 unchanged
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-08-haven-hangar-main556.json'); CT = jl(CONP)
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); assert CHK['allPass']
assert REP['contract'] == sha(CONP) and REP['layout'] == sha(os.path.join(HERE, 'f8_layout.json'))
SCENE = os.path.join(WALLWORK, 'scene', 'scene.json'); WALLSRC = os.path.join(GA, 'ART-WORLD-08-haven-hangar-v1', 'candidate-wall-p0', 'source', 'h8_scene.py')
MI = 'MI_W08_HavenFloor'; TX = {k: 'textures/' + v for k, v in TEX['files'].items()}; files = {}
for pid, p in REP['parts'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for k, v in TEX['files'].items(): files['textures/' + v] = os.path.join(WORK, 'tex', v)
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('H8F_') and f.endswith('.png')); assert len(views) == 4, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json'); files['reports/scene.json'] = SCENE
SRC = ['f8_layout.json', 'f8_build.py', 'f8_tex.py', 'f8_render.py', 'f8_check_bl.py', 'f8_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'f8_README_floor.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
srcsha = {f: sha(os.path.join(HERE, f)) for f in SRC}
rows = []
for part in CT['backup']['parts']:
    pid = part['id']; p = REP['parts'][pid]
    rows.append({'part': pid, 'role': part['role'], 'sourceId': part['sourceId'],
                 'installed': {'ueAsset': part['ueAsset'], 'nativeAsset': part['nativeAsset'], 'sourceFbx': part['sourceFbx'], 'slot0': part['slots'][0], 'material': '/Game/Wayfarer/Runtime/World/Materials/MI_' + part['slots'][0]},
                 'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'node': p['node'], 'triangles': p['triangles'], 'changedRecords': p['changedRecords'], 'uv0': 'world-scale, 1 tile = %d cm along the original UV0 directions (top face u = -y / 900, v = -x / 900)' % REP['tileCm']},
                 'bind': {'slot': 0, 'slotName': part['slots'][0], 'materialInstance': MI},
                 'replace': 'import the candidate FBX as a NEW private static mesh (suggested /Game/Wayfarer/Runtime/World/Haven556/SM_W08_%s); keep the component transform; override slot 0 with %s; floor collision / height stay on the original wcontact actors' % (pid, MI),
                 'rollback': 'point the component back to %s (native sha %s) with MI_%s; delete nothing installed' % (part['ueAsset'], part['nativeAsset']['sha256'][:12], part['slots'][0])})
binding = {'schema': 'f8-binding/1', 'task': 'MAIN556 backup (independent of candidate-wall-p0)', 'contract': {'path': os.path.relpath(CONP, GAME).replace(os.sep, '/'), 'sha256': sha(CONP)},
           'materialInstance': {'name': MI, 'parent': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior', 'textures': {'BaseColor': TX['BC'], 'ORM': TX['ORM'], 'Normal': 'the installed FlatNormal (contract materialReuse rule) - no new normal map'},
                                'scalars': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0}, 'import': {TX['BC']: 'sRGB on, Default (DXT1), wrap', TX['ORM']: 'sRGB off, Masks (DXT1), wrap'}, 'sharedBy': 'slot 0 of both floors (one private MI)'},
           'parts': rows, 'unchangedButReferenced': 'painted lines (wmat_0011 parts incl. 00348 / 00422 / 00702-00705 / 00722-00727), floor rails, collision, every other haven part: installed native SHA in the contract / import-manifest (b34c59f6)'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
cost = {'triangles': {'before': sum(p['triangles'] for p in REP['parts'].values()), 'after': sum(p['triangles'] for p in REP['parts'].values()), 'added': 0}, 'budgetAddedTriangles': CT['backup']['budget']['maxAddedTriangles'],
        'textureSets': 1, 'textureSize': TEX['size'], 'approxGpuMiBWithMips': TEX['approxGpuMiBWithMips'], 'budgetMiB': CT['backup']['budget']['maxAdditionalTextureMiBWithMipsApprox'], 'privateMaterialInstances': 1,
        'budgetMIs': CT['backup']['budget']['maxPrivateMaterialInstances'], 'drawCalls': 'unchanged', 'collision': 'none authored; originals untouched'}
assert cost['triangles']['added'] <= cost['budgetAddedTriangles'] and cost['approxGpuMiBWithMips'] <= cost['budgetMiB'] + 1e-6
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-08-haven-hangar-v1/candidate-floor-p0', 'task': 'MAIN556 backup (Claude), independent and separately revertible', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': binding['contract'], 'sourceDirectory': 'ART-WORLD-08-haven-hangar-v1/source-floor-p0', 'sourceSha256': srcsha, 'previewScene': {'script': 'candidate-wall-p0/source/h8_scene.py', 'sha256': sha(WALLSRC)},
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'f8_README_floor.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
