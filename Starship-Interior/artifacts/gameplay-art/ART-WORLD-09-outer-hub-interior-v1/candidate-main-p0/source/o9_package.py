# ART-WORLD-09 candidate-main-p0 (Claude, MAIN559): freeze the main item once - binding.json (per instance / slot, source -> candidate -> rollback with SHA),
# witnesses.json (three axis witnesses per changed mesh), cost.json, then w6_freeze copies FBX / textures / views / reports / editable source and checks SHA256SUMS.
# The two floors are referenced (MAIN430 candidate-material-p1 FBX + T_W05_Floor set by SHA), not copied. Usage: python o9_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF, k6_fbxio as K
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-main-p0'); TOP = WF.guard_top(LAB, ['## MAIN559'])
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-09-outer-hub-interior-main559.json'); CT = jl(CONP)
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); FLR = jl(os.path.join(WORK, 'floor-reuse-check.json'))
assert CHK['allPass'] and FLR['allPass'] and REP['contract'] == sha(CONP) and REP['layout'] == sha(os.path.join(HERE, 'o9_layout.json'))
PRE = CT['materialRule']['privatePrefix']; PARENT = CT['materialRule']['parent']; TX = {k: 'textures/' + v for k, v in TEX['files'].items()}
MI = {'MI_W09_HubInterior': {'parent': PARENT, 'textures': {'BaseColor': TX['BC'], 'Normal': TX['N'], 'ORM': TX['ORM']}, 'scalars': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'slots': ['MI_W05_GreyWall', 'MI_W05_GreyDark'], 'what': 'walls, ceilings, structure, counter (trim page)'},
      'MI_W09_ServiceWarm': {'parent': PARENT, 'textures': {'BaseColor': TX['BC'], 'Normal': TX['N'], 'ORM': TX['ORM']}, 'scalars': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'slots': ['MI_W05_GreyAccent'], 'what': 'the warm service board of the counter backboard (same page, own instance so the existing warm mark can be tuned alone)'},
      'MI_W09_Floor': {'parent': PARENT, 'textures': {'BaseColor': FLR['package'] + '/textures/T_W05_Floor_BC.png', 'Normal': FLR['package'] + '/textures/T_W05_Floor_N.png', 'ORM': FLR['package'] + '/textures/T_W05_Floor_ORM.png'},
                       'textureSha256': FLR['textures'], 'scalars': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'slots': ['MI_W05_GreyFloor'], 'what': 'both floors: the MAIN430 MI_W05P1_Floor parameters (tint 1, roughness x1, metallic 0, normal 1), reused not redrawn'}}
for k in MI: MI[k]['path'] = PRE + k
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for v in TEX['files'].values(): files['textures/' + v] = os.path.join(WORK, 'tex', v)
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('O9M_') and f.endswith('.png')); assert len(views) == 4, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
for f in ('build-report.json', 'check-blender.json', 'floor-reuse-check.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/scene.json'] = os.path.join(WORK, 'scene', 'scene.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['o9_layout.json', 'o9_build.py', 'o9_floor_check.py', 'o9_tex.py', 'o9_scene.py', 'o9_render.py', 'o9_check_bl.py', 'o9_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'o9_README_main.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
# ---------- per-instance / per-slot binding with rollback
rows = []
for part in CT['main']['parts']:
    name = part['name']; floor = 'Floor_' in name
    cand = {'fbx': FLR['floors'][part['id']]['candidateFbx'], 'sha256': FLR['floors'][part['id']]['candidateSha256'], 'note': 'MAIN430 UV0-only FBX, referenced (not copied)'} if floor else {'fbx': REP['pieces'][name]['fbx'], 'sha256': REP['pieces'][name]['sha256']}
    slots = [{'index': i, 'slot': s, 'installed': '/Game/Station434/Materials/' + s, 'candidate': PRE + ('MI_W09_Floor' if s == 'MI_W05_GreyFloor' else 'MI_W09_ServiceWarm' if s == 'MI_W05_GreyAccent' else 'MI_W09_HubInterior')} for i, s in enumerate(part['slots'])]
    rows.append({'instance': part['id'], 'piece': name, 'assembly': part['assembly'], 'installed': {'ueAsset': part['ueAsset'], 'nativeAsset': part['nativeAsset'], 'sourceFbx': part['sourceFbx']},
                 'candidate': cand, 'suggestedAsset': PRE + 'Meshes/' + name, 'slots': slots,
                 'replace': 'import as a NEW private static mesh %s (import rules of the contract: normals imported, scale 1, no collision / materials / Nanite); point only this north row at it; NoCollision, the 34 contact boxes stay' % (PRE + 'Meshes/' + name),
                 'rollback': 'point the row back to %s (native sha %s) with its original slot materials; nothing installed is deleted' % (part['ueAsset'], part['nativeAsset']['sha256'][:12])})
binding = {'schema': 'o9-binding/1', 'task': 'MAIN559 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstances': MI,
           'import': {TX['BC']: 'sRGB on, Default (DXT1)', TX['N']: 'Normalmap (BC5), DirectX as authored - no green flip', TX['ORM']: 'sRGB off, Masks (DXT1): R AO, G roughness, B metallic'},
           'rows': rows, 'untouchedRows': [p['id'] for p in CT['protection']['parts']] + [p['id'] for p in CT['backup']['parts']]}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
# ---------- three axis witnesses per changed mesh (the candidate vertex at each piece-local UE extreme)
wit = {}
for name, p in REP['pieces'].items():
    d = K.read(os.path.join(WORK, *p['fbx'].split('/'))); g = [x for x in [n for n in d['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]; V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); Lc = V[:, [1, 0, 2]]
    part = [q for q in CT['main']['parts'] if q['name'] == name][0]; row = part['assembly']; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; out = []
    for ax, lab in ((0, '+x'), (1, '+y'), (2, '+z')):
        i = int(np.lexsort((Lc[:, (ax + 2) % 3], Lc[:, (ax + 1) % 3], -Lc[:, ax]))[0])
        out.append({'extremeOfPieceLocalUe': lab, 'rawFbxCm': V[i].round(4).tolist(), 'pieceLocalUeCm': Lc[i].round(4).tolist(), 'siteUeCmOfFirstInstance': (Rm @ Lc[i] + np.array(row['locationUeCm'])).round(4).tolist(), 'contractExtreme': part['boundsPieceLocalUeCm'][1][ax]})
    wit[name] = out
json.dump({'rule': CT['coordinateRule'], 'witnesses': wit}, open(os.path.join(WORK, 'witnesses.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['witnesses.json'] = os.path.join(WORK, 'witnesses.json')
inst_add = sum((REP['pieces'][q['name']]['trianglesAfter'] - REP['pieces'][q['name']]['trianglesBefore']) for q in CT['main']['parts'] if q['name'] in REP['pieces'])
cost = {'uniqueTriangles': REP['totals'], 'instanceTrianglesAdded': inst_add, 'budgetNetAdditionalUnique': CT['main']['limits']['netAdditionalUniqueTriangles'],
        'newTextureSets': {'T_W09_HubInterior 2048 BC/N/ORM': TEX['approxGpuMiBWithMips']}, 'reusedTextureSets': {'T_W05_Floor 1024 BC/N/ORM (MAIN430 author candidate, not yet installed)': 2.67},
        'privateMaterialInstances': len(MI), 'budgetPrivateMI': CT['main']['limits']['privateMI'], 'perPiece': {k: [v['trianglesBefore'], v['trianglesAfter']] for k, v in REP['pieces'].items()}, 'collision': 'none authored; 34 original contact boxes untouched'}
assert REP['totals']['netAddedUnique'] <= cost['budgetNetAdditionalUnique'] and len(MI) <= cost['budgetPrivateMI']
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-09-outer-hub-interior-v1/candidate-main-p0', 'task': 'MAIN559 main (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': binding['contract'],
       'sourceDirectory': 'ART-WORLD-09-outer-hub-interior-v1/source-main-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'reusedFloor': {'package': FLR['package'], 'sha256sums': FLR['sha256sums']},
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'o9_README_main.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
