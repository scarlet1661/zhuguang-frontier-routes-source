# ART-WORLD-13 candidate-rocks-p0 (Claude, MAIN568 main): freeze the main item once - binding.json (per instance / slot: installed -> candidate -> rollback with
# SHA), witnesses.json, cost.json, reports/attempt-views.json, then w6_freeze. Reused / released packages mapped by path / SHA, never copied.
# Usage: python t3_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF, k6_fbxio as K
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-rocks-p0'); TOP = WF.guard_top(LAB, ['## MAIN568'])
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json'); CT = jl(CONP); DEST = '/Game/World428/Finish568/'
REP = jl(os.path.join(WORK, 'build-report.json')); TEX = jl(os.path.join(WORK, 'tex', 'tex-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); SCN = jl(os.path.join(WORK, 'scene', 'scene.json'))
assert CHK['allPass'] and REP['contract']['sha256'] == sha(CONP) and TEX['metallicMax'] == 0
for k, v in TEX['files'].items(): assert sha(os.path.join(WORK, 'tex', v['file'])) == v['sha256'], k
TX = {k: 'textures/' + v['file'] for k, v in TEX['files'].items()}; PARENT = CT['materialParent']
MI = {'MI_W13_RockMass': {'pieces': ['SM_W04_Mine_RockMain', 'SM_W04_Mine_RockB', 'SM_W04_Mine_RockC'], 'tint': [1.0, 1.0, 1.0], 'what': 'the three rock bodies 005-007: bedding bands, joint blocks, a little regolith on up-facing ground'},
      'MI_W13_RockLoose': {'pieces': ['SM_W04_Mine_Boulder'], 'tint': [0.92, 0.90, 0.88], 'what': 'the seven tumbling boulders 013-019: thinner bands, no regolith, a touch darker than the bodies so loose rubble separates from bedrock'}}
for k in MI: MI[k].update({'path': DEST + k, 'parent': PARENT, 'textures': {'BaseColor': TX['BC'], 'Normal': TX['N'], 'ORM': TX['ORM']}, 'scalars': {'Tint (linear)': MI[k]['tint'], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0},
                           'note': 'colours baked LINEAR -> sRGB once; ORM.B (metallic) is 0 everywhere; no emissive'})
files = {}
for name, p in REP['pieces'].items():
    src = os.path.join(WORK, *p['fbx'].split('/')); assert sha(src) == p['sha256']; files[p['fbx']] = src
for v in TEX['files'].values(): files['textures/' + v['file']] = os.path.join(WORK, 'tex', v['file'])
DELIVER = ('berth-north', 'arrival'); views = ['T3R_%s_%s.png' % (v, s) for v in DELIVER for s in ('before', 'after')]
for f in views: files['views/' + f] = os.path.join(WORK, 'views', f)
att = {'rule': 'pixels whose largest channel step between before and after exceeds 6 / 12 (of 255); same camera, sun, exposure, released equipment and cut face in both', 'views': {}}
for v in ('berth-north', 'arrival', 'overview'):
    a = np.asarray(Image.open(os.path.join(WORK, 'views', 'T3R_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(WORK, 'views', 'T3R_%s_after.png' % v)).convert('RGB')).astype(int); m = np.abs(a - b).max(2)
    att['views'][v] = {'px>6': int((m > 6).sum()), 'px>12': int((m > 12).sum()), 'delivered': v in DELIVER, 'role': SCN['cameras'][v]['role']}
att['note'] = 'overview rendered for the record only: the contract limits the main item to two CPU pairs and says the overview cannot stand in for normal distance'
json.dump(att, open(os.path.join(WORK, 'attempt-views.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['reports/attempt-views.json'] = os.path.join(WORK, 'attempt-views.json')
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/tex-report.json'] = os.path.join(WORK, 'tex', 'tex-report.json'); files['reports/scene.json'] = os.path.join(WORK, 'scene', 'scene.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['t3_build.py', 't3_tex.py', 't3_scene.py', 't3_render.py', 't3_check_bl.py', 't3_package.py', 'k6_fbxio.py', 'w6_freeze.py', 't3_README_main.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
rows = []
for q in [q for q in CT['scope']['instances'] if q['group'] == 'main']:
    name = q['mesh']; p = REP['pieces'][name]; mi = [k for k, v in MI.items() if name in v['pieces']][0]
    rows.append({'instance': q['assembly']['id'], 'piece': name, 'assembly': q['assembly'], 'installed': {'activeAsset': p['activeAsset'], 'native': p['installed'], 'source': p['source']},
                 'candidate': {'fbx': p['fbx'], 'sha256': p['sha256'], 'suggestedAsset': DEST + 'Meshes/' + name},
                 'slots': [{'index': 0, 'slot': p['slots'][0], 'installedMaterial': p['slots'][0] + ' (the installed instance, unchanged)', 'candidate': DEST + mi}],
                 'replace': 'belt_mine-only private visual override of this row to %s after the original scene is built; the original query collider stays (zero geometry: positions / indices / normals byte-identical)' % (DEST + 'Meshes/' + name),
                 'rollback': 'drop the override: the row returns to %s (native sha %s) with MI_W04_GreyRock; nothing installed is deleted' % (p['activeAsset'], p['installed']['sha256'][:12])})
binding = {'schema': 't3-binding/1', 'task': 'MAIN568 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'materialInstances': MI,
           'import': {TX['BC']: 'sRGB on, Default (DXT1)', TX['N']: 'Normalmap (BC5), DirectX - no green flip', TX['ORM']: 'sRGB off, Masks (DXT1)'},
           'meshImport': 'import normals as authored (RockC ByVertice, the others ByPolygonVertex - keep the native mapping), recompute tangents (MikkTSpace) for the new UV0; Use Full Precision UVs recommended (UV0 inside 0..1, one unique unwrap per mesh on a 2048 page)',
           'shared': 'one 2048 page T_W13_BeltRock: RockMain / RockB / RockC / Boulder each in its own region (build-report regions); the page is private to these ten rows', 'private': list(MI),
           'notTouched': 'installed MI_W04_GreyRock (still used by the other rows that point at it), MAIN563 equipment (T_W11 page), MAIN563 cut face (MI_W11_CutFace), decks 008 / 009 (backup item), every other row / site, lights, exposure, routes, colliders',
           'rows': rows}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['binding.json'] = os.path.join(WORK, 'binding.json')
wit = {}
for name, p in REP['pieces'].items():
    V = K.value([x for x in [n for n in K.read(os.path.join(WORK, *p['fbx'].split('/')))['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0].one('Vertices').props[0]).reshape(-1, 3)
    for w in CT['scope']['meshes'][name]['axisWitnesses']: assert np.abs(V - np.array(w['rawFbxCm'])).sum(1).min() < 2e-3, (name, w)
    wit[name] = {'contractWitnessesFound': len(CT['scope']['meshes'][name]['axisWitnesses']), 'rawBoundsCm': [V.min(0).round(4).tolist(), V.max(0).round(4).tolist()], 'contractBoundsCm': CT['scope']['meshes'][name]['boundsRawFbxCm']}
    assert np.allclose(wit[name]['rawBoundsCm'], wit[name]['contractBoundsCm'], atol=1e-3), name
json.dump({'rule': 'zero geometry: every contract axis witness is a vertex of the candidate and the raw bounds equal the contract bounds; piece-local UE = (raw.y, raw.x, raw.z)', 'witnesses': wit},
          open(os.path.join(WORK, 'witnesses.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['witnesses.json'] = os.path.join(WORK, 'witnesses.json')
cost = {'netAddedTriangles': 0, 'geometryChanges': False, 'newTextureSets': {'T_W13_BeltRock 2048 BC/N/ORM': TEX['approxGpuMiBWithMips']}, 'textureMemoryNote': 'MiB with mips: BC DXT1 + N BC5 + ORM DXT1 at 2048 (estimate from texel counts)',
        'privateMaterialInstances': len(MI), 'limits': CT['limits']['main'], 'texelScaleCm': {k: {'planar': v['cmPerTexelPlanar'], 'surfaceMedian': v['cmPerTexelOnSurface']['median'], 'surfaceMax': v['cmPerTexelOnSurface']['max'], 'instanceScales': v['scales']} for k, v in REP['pieces'].items()},
        'collision': 'none authored; originals kept'}
assert len(MI) <= CT['limits']['main']['maxPrivateMI'] and CT['limits']['netAddedTriangles'] == 0
json.dump(cost, open(os.path.join(WORK, 'cost.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); files['cost.json'] = os.path.join(WORK, 'cost.json')
man = {'package': 'ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0', 'task': 'MAIN568 main (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': binding['contract'],
       'sourceDirectory': 'ART-WORLD-13-belt-mine-rocks-v1/source-main-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True, 'cost': cost}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 't3_README_main.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
