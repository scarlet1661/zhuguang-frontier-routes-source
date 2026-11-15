# ART-WORLD-08 candidate-wall-p0 (Claude, MAIN556): freeze the main item once. Writes binding.json (per-part replace / bind / rollback with SHA),
# cost.json, then w6_freeze copies FBX / textures / views / reports / editable source into candidate-wall-p0 and verifies SHA256SUMS.
# Usage: python h8_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); PKG = os.path.join(HERE, '..', 'candidate-wall-p0')
TOP = WF.guard_top(LAB, ['## MAIN557 · 等待制作期间修正桌面版本识别', '## MAIN556'])        # MAIN557 = engineering-only; says Claude continues MAIN556 unchanged
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-08-haven-hangar-main556.json'); CT = jl(CONP)
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); assert CHK['allPass']
assert REP['contract'] == sha(CONP) and REP['layout'] == sha(os.path.join(HERE, 'h8_layout.json'))
MI = 'MI_W08_HavenWarehouseWall'; TX = {k: 'textures/' + v for k, v in TEX['files'].items()}
files = {}
for pid, p in REP['parts'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for k, v in TEX['files'].items(): files['textures/' + v] = os.path.join(WORK, 'tex', v)
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('H8W_') and f.endswith('.png')); assert len(views) == 4, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/scene.json'] = os.path.join(WORK, 'scene', 'scene.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['h8_layout.json', 'h8_build.py', 'h8_tex.py', 'h8_scene.py', 'h8_render.py', 'h8_check_bl.py', 'h8_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'h8_README_wall.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
srcsha = {f: sha(os.path.join(HERE, f)) for f in SRC}
# ---------- binding / replace / rollback ----------
rows = []
for part in CT['main']['parts']:
    pid = part['id']; p = REP['parts'][pid]
    rows.append({'part': pid, 'role': part['role'], 'sourceId': part['sourceId'],
                 'installed': {'ueAsset': part['ueAsset'], 'nativeAsset': part['nativeAsset'], 'sourceFbx': part['sourceFbx'], 'slot0': part['slots'][0], 'material': '/Game/Wayfarer/Runtime/World/Materials/MI_' + part['slots'][0]},
                 'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'node': p['node'], 'slot0Name': p['slot'], 'triangles': p['trianglesAfter'], 'uvLayers': ['UVMap (UV0, MAIN556 trim page)', 'SourceProjection (UV1, original per-axis projection kept)']},
                 'bind': {'slot': 0, 'slotName': part['slots'][0], 'materialInstance': MI},
                 'replace': 'import the candidate FBX as a NEW private static mesh (suggested /Game/Wayfarer/Runtime/World/Haven556/SM_W08_%s); keep the component transform; override slot 0 with %s; collision stays on the original wcontact actors' % (pid, MI),
                 'rollback': 'point the component back to %s (native sha %s) with material MI_%s; delete nothing installed' % (part['ueAsset'], part['nativeAsset']['sha256'][:12], part['slots'][0])})
binding = {'schema': 'h8-binding/1', 'task': 'MAIN556 main', 'contract': {'path': os.path.relpath(CONP, GAME).replace(os.sep, '/'), 'sha256': sha(CONP)},
           'materialInstance': {'name': MI, 'parent': CT['materialReuse']['suggestedParent'] if 'suggestedParent' in CT['materialReuse'] else '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior',
                                'textures': {'BaseColor': TX['BC'], 'Normal': TX['N'], 'ORM': TX['ORM']}, 'scalars': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0},
                                'import': {TX['BC']: 'sRGB on, Default (DXT1)', TX['N']: 'Normalmap (BC5), DirectX green as authored - do NOT flip', TX['ORM']: 'sRGB off, Masks (R AO, G roughness, B metallic)'},
                                'sharedBy': 'slot 0 of all 18 parts (one private MI)'},
           'parts': rows, 'unchangedButReferenced': 'every other haven FreightHangar part, moving door, signs, lights, colliders, painted lines: by their installed native SHA in the contract / import-manifest (b34c59f6)'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
cost = {'triangles': REP['totals'], 'budgetAddedTrianglesLOD0': CT['main']['budget']['maxAddedTrianglesLOD0'], 'textureSets': 1, 'textureSize': TEX['size'],
        'approxGpuMiBWithMips': TEX['approxGpuMiBWithMips'], 'budgetMiB': CT['main']['budget']['maxAdditionalTextureMiBWithMipsApprox'], 'privateMaterialInstances': 1, 'budgetMIs': CT['main']['budget']['maxPrivateMaterialInstances'],
        'perRole': {r: {'parts': sum(1 for p in REP['parts'].values() if p['role'] == r), 'trianglesBefore': sum(p['trianglesBefore'] for p in REP['parts'].values() if p['role'] == r), 'trianglesAfter': sum(p['trianglesAfter'] for p in REP['parts'].values() if p['role'] == r)} for r in sorted({p['role'] for p in REP['parts'].values()})},
        'drawCalls': 'unchanged (one slot per part, same part count)', 'collision': 'none authored; originals untouched'}
assert cost['triangles']['netAdded'] <= cost['budgetAddedTrianglesLOD0'] and cost['approxGpuMiBWithMips'] <= cost['budgetMiB'] + 1e-6
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-08-haven-hangar-v1/candidate-wall-p0', 'task': 'MAIN556 main (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': binding['contract'], 'sourceDirectory': 'ART-WORLD-08-haven-hangar-v1/source-wall-p0', 'sourceSha256': srcsha, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
       'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'h8_README_wall.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
