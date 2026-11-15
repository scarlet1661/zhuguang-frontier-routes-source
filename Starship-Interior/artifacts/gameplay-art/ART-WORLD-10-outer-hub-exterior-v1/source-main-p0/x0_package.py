# ART-WORLD-10 candidate-main-p0 (Claude, MAIN561): freeze the main item once - binding.json (per instance / slot: installed -> candidate -> rollback with SHA),
# witnesses.json (three axis witnesses per changed mesh), cost.json, then w6_freeze. Reused packages are mapped by path / SHA, never copied. Usage: python x0_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF, k6_fbxio as K
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-main-p0'); TOP = WF.guard_top(LAB, ['## MAIN562 · 北辰地坪私有参数校准与取景修正', '## MAIN561'])      # MAIN562 = engineering-only; says Claude continues MAIN561
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-10-outer-hub-exterior-main561.json'); CT = jl(CONP); DEST = CT['integrationDestination']
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); assert CHK['allPass'] and REP['contract'] == sha(CONP) and REP['layout'] == sha(os.path.join(HERE, 'x0_layout.json'))
TX = {k: 'textures/' + v for k, v in TEX['files'].items()}; PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'
MI = {'MI_W10_HubPaint': {'slot': 'MI_W04_GreyStructure', 'what': 'cool-white building faces, plinth, roofs, the supply-arm beam'}, 'MI_W10_Frame': {'slot': 'MI_W04_GreyDark', 'what': 'dark structure, legs, ribs, rails, frames, cargo doors'}}
for k in MI: MI[k].update({'path': DEST + k, 'parent': PARENT, 'textures': {'BaseColor': TX['BC'], 'Normal': TX['N'], 'ORM': TX['ORM']}, 'scalars': {'Tint (linear)': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0},
                           'note': 'colours are baked LINEAR -> sRGB once in the page, so Tint stays neutral; metallic lives in ORM.B (not a constant)'})
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for v in TEX['files'].values(): files['textures/' + v] = os.path.join(WORK, 'tex', v)
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('X0M_') and f.endswith('.png')); assert len(views) == 4, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/scene.json'] = os.path.join(WORK, 'scene', 'scene.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['x0_layout.json', 'x0_build.py', 'x0_tex.py', 'x0_scene.py', 'x0_render.py', 'x0_check_bl.py', 'x0_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'x0_README_main.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
rows = []
for name, p in REP['pieces'].items():
    for iid in p['instances']:
        rows.append({'instance': iid, 'piece': name, 'mode': p['mode'], 'installed': {'activeAsset': p['activeAsset'], 'native': p['native'], 'source': p['source']},
                     'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name},
                     'slots': [{'index': i, 'slot': s, 'candidate': (DEST + 'MI_W10_HubPaint') if s == 'MI_W04_GreyStructure' else (DEST + 'MI_W10_Frame') if s == 'MI_W04_GreyDark' else 'KEEP the installed glass / lamp-face material (UV0 of these faces unchanged)'} for i, s in enumerate(p['slots'])],
                     'replace': 'north-only private override of this row to %s, applied AFTER the industrial cloning and AFTER the StationInterior window-shell assignment; keep the original query collider separate%s' % (DEST + 'Meshes/' + name, ' (geometry changed inside the original solids)' if p['mode'] == 'rebuilt' else ' (geometry identical: only UV0 / tangents differ)'),
                     'rollback': 'drop the override: the row returns to %s (native sha %s) with its installed slot materials; nothing installed is deleted' % (p['activeAsset'], p['native']['sha256'][:12])})
binding = {'schema': 'x0-binding/1', 'task': 'MAIN561 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstances': MI, 'import': {TX['BC']: 'sRGB on, Default (DXT1)', TX['N']: 'Normalmap (BC5), DirectX - no green flip', TX['ORM']: 'sRGB off, Masks (DXT1)'},
           'reusedByReference': {'windowShellSource': REP['pieces']['SM_W04_Hub_Terminal']['source'], 'world04Sources': 'ART-WORLD-04 staging-p0 FBX by SHA (see build-report)', 'world04MaterialCandidate': CT['reuse'][0]},
           'rows': rows, 'untouched': 'every other outer_hub row, glass / lamp-face materials, station interior, ship, lights / sun / exposure, colliders, routes'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
ASM = {r['id']: r for r in jl(CT['currentAssembly']['path'])['pieces']}; wit = {}
for name, p in REP['pieces'].items():
    V = K.value([x for x in [n for n in K.read(os.path.join(WORK, *p['fbx'].split('/')))['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0].one('Vertices').props[0]).reshape(-1, 3); Lc = V[:, [1, 0, 2]]
    row = ASM[p['instances'][0]]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; out = []
    for ax, lab in ((0, '+x'), (1, '+y'), (2, '+z')):
        i = int(np.lexsort((Lc[:, (ax + 2) % 3], Lc[:, (ax + 1) % 3], -Lc[:, ax]))[0]); site = Rm @ Lc[i] + np.array(row['locationUeCm'])
        out.append({'extremeOfPieceLocalUe': lab, 'rawFbxCm': V[i].round(4).tolist(), 'pieceLocalUeCm': Lc[i].round(4).tolist(), 'siteUeCmOfFirstInstance': site.round(4).tolist(), 'installedBoundsMaxSite': row['boundsUeCm'][1][ax]})
    wit[name] = out
json.dump({'rule': 'piece-local UE = (raw.y, raw.x, raw.z); site = location + [x y z axes] . local (ART-WORLD-04 convention, as installed)', 'witnesses': wit}, open(os.path.join(WORK, 'witnesses.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['witnesses.json'] = os.path.join(WORK, 'witnesses.json')
inst_add = sum((p['trianglesAfter'] - p['trianglesBefore']) * len(p['instances']) for p in REP['pieces'].values())
cost = {'uniqueTriangles': REP['totals'], 'instanceTrianglesAdded': inst_add, 'budgetNetAdded': CT['limits']['main']['maxNetAddedTriangles'], 'newTextureSets': {'T_W10_HubExterior 2048 BC/N/ORM': TEX['approxGpuMiBWithMips']},
        'privateMaterialInstances': len(MI), 'budgetPrivateMI': CT['limits']['main']['maxPrivateMI'], 'perPiece': {k: [v['mode'], v['trianglesBefore'], v['trianglesAfter'], len(v['instances'])] for k, v in REP['pieces'].items()}, 'collision': 'none authored; originals kept by engineering'}
assert REP['totals']['netAddedUnique'] <= cost['budgetNetAdded'] and inst_add <= cost['budgetNetAdded'] and len(MI) <= cost['budgetPrivateMI']
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-10-outer-hub-exterior-v1/candidate-main-p0', 'task': 'MAIN561 main (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': binding['contract'],
       'sourceDirectory': 'ART-WORLD-10-outer-hub-exterior-v1/source-main-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'x0_README_main.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n, 'instance tris added', inst_add)
