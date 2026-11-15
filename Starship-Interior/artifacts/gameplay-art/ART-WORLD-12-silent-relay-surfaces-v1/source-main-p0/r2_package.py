# ART-WORLD-12 candidate-main-p0 (Claude, MAIN565): freeze the main item once - binding.json (per instance / visual state / slot, installed -> candidate -> rollback),
# witnesses.json, cost.json, then w6_freeze. Reused packages mapped by path / SHA, not copied. Usage: python r2_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF, k6_fbxio as K
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-main-p0'); TOP = WF.guard_top(LAB, ['## MAIN566', '## MAIN565'])        # MAIN566 = engineering-only (MAIN563 import); says Claude continues MAIN565
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-12-silent-relay-surfaces-main565.json'); CT = jl(CONP); DEST = CT['integration']['destination']
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); assert CHK['allPass'] and REP['contract'] == sha(CONP) and REP['layout'] == sha(os.path.join(HERE, 'r2_layout.json'))
TX = {k: 'textures/' + v for k, v in TEX['files'].items()}; PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'
MI = {'MI_W12_RelayStructure': {'slot': 'MI_W04_GreyStructure', 'what': 'spine chords: bleached chalky paint with peeled patches'},
      'MI_W12_RelayFrame': {'slot': 'MI_W04_GreyDark', 'what': 'dark frames, bracing, cradle, array bars'},
      'MI_W12_RelayArray': {'slot': 'MI_W04_GreyPanel', 'what': 'array plates and the cradle core: the torn mesh samples the WORN region, the restored mesh the REST region (same instance, different UV)'}}
for k in MI: MI[k].update({'path': DEST + k, 'parent': PARENT, 'textures': {'BaseColor': TX['BC'], 'Normal': TX['N'], 'ORM': TX['ORM']}, 'scalars': {'Tint (linear)': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'emissive': False})
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for v in TEX['files'].values(): files['textures/' + v] = os.path.join(WORK, 'tex', v)
views = sorted(f for f in os.listdir(os.path.join(WORK, 'views')) if f.startswith('R2M_') and f.endswith('.png')); assert len(views) == 4, views
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/scene.json'] = os.path.join(WORK, 'scene', 'scene.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['r2_layout.json', 'r2_build.py', 'r2_tex.py', 'r2_scene.py', 'r2_render.py', 'r2_check_bl.py', 'r2_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'r2_README_main.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
ASM = {q['id']: q['assembly'] for q in CT['scope']['parts']}; rows = []
for name, p in REP['pieces'].items():
    for iid in p['instances']:
        rows.append({'instance': iid, 'piece': name, 'mode': p['mode'], 'assembly': ASM[iid], 'installed': {'activeAsset': p['activeAsset'], 'native': p['installed'], 'source': p['source']},
                     'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name},
                     'slots': [{'index': i, 'slot': s, 'candidate': DEST + {'MI_W04_GreyStructure': 'MI_W12_RelayStructure', 'MI_W04_GreyDark': 'MI_W12_RelayFrame', 'MI_W04_GreyPanel': 'MI_W12_RelayArray'}[s]} for i, s in enumerate(p['slots'])],
                     'replace': ('silent_relay-only private visual override (Online branch unchanged: 004/restored replaces 004 only when WFRelayProject::Online; 005 / 006 stay torn); original query collider kept; '
                                 + ('geometry changed only inside the original solids' if p['mode'] == 'rebuilt' else 'geometry identical - only UV0 / tangents differ')),
                     'rollback': 'drop the override: the row returns to %s (native sha %s) with its installed slot materials; nothing installed is deleted' % (p['activeAsset'], (p['installed'] or {}).get('sha256', '')[:12])})
binding = {'schema': 'r2-binding/1', 'task': 'MAIN565 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstances': MI,
           'import': {TX['BC']: 'sRGB on, Default (DXT1)', TX['N']: 'Normalmap (BC5), DirectX - no green flip', TX['ORM']: 'sRGB off, Masks (DXT1)'}, 'meshImport': 'Use Full Precision UVs recommended (|u| <= ~5.8)',
           'rows': rows, 'untouched': 'deck wreck (backup), other dishes / masts / radiators / modules, debris 007-016, buoys 017-022, ship, berth, lights / exposure, colliders, routes, Online timing'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
wit = {}
for name, p in REP['pieces'].items():
    V = K.value([x for x in [n for n in K.read(os.path.join(WORK, *p['fbx'].split('/')))['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0].one('Vertices').props[0]).reshape(-1, 3); Lc = V[:, [1, 0, 2]]
    row = ASM[p['instances'][0]]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; out = []
    for ax, lab in ((0, '+x'), (1, '+y'), (2, '+z')):
        i = int(np.lexsort((Lc[:, (ax + 2) % 3], Lc[:, (ax + 1) % 3], -Lc[:, ax]))[0])
        out.append({'extremeOfPieceLocalUe': lab, 'rawFbxCm': V[i].round(4).tolist(), 'pieceLocalUeCm': Lc[i].round(4).tolist(), 'siteUeCmOfFirstInstance': (Rm @ Lc[i] + np.array(row['locationUeCm'])).round(4).tolist()})
    wit[name] = out
json.dump({'rule': 'piece-local UE = (raw.y, raw.x, raw.z); site = location + [x y z axes] . local', 'witnesses': wit}, open(os.path.join(WORK, 'witnesses.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['witnesses.json'] = os.path.join(WORK, 'witnesses.json')
cost = {'triangles': REP['totals'], 'budgetNetAdded': CT['limits']['main']['maxNetAddedTriangles'], 'newTextureSets': {'T_W12_Relay 2048 BC/N/ORM': TEX['approxGpuMiBWithMips']}, 'privateMaterialInstances': len(MI), 'budgetPrivateMI': CT['limits']['main']['maxPrivateMI'],
        'perPiece': {k: [v['mode'], v['trianglesBefore'], v['trianglesAfter'], len(v['instances'])] for k, v in REP['pieces'].items()}, 'collision': 'none authored; originals kept'}
assert REP['totals']['netAddedPerInstance'] <= cost['budgetNetAdded'] and len(MI) <= cost['budgetPrivateMI']
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-12-silent-relay-surfaces-v1/candidate-main-p0', 'task': 'MAIN565 main (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': binding['contract'],
       'sourceDirectory': 'ART-WORLD-12-silent-relay-surfaces-v1/source-main-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'r2_README_main.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
