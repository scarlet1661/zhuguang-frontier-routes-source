# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574): freeze once - SM_W14_MotherRock FBX + the editable source, assembly.json (one row at the site origin,
# identity axes, two slots -> installed MI_W13_RockMass / MI_W11_CutFace, collision suggestion, rollback = remove the row), joints.json (backup: intentional
# rock-to-rock joins, deck seats, clear rows, runtime pad / cut face 004 landing, MAIN572 reuse verdict, pedestal decision), the build / Blender / coplanar /
# landing / visibility reports, and the two native same-camera CPU pairs. Installed materials / textures are referenced by path / SHA, never copied.
# Usage: python f4_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json'); CT = jl(CONP)
PKG = os.path.join(CT['output']['root'], CT['output']['candidate']); assert os.path.normcase(os.path.abspath(os.path.join(HERE, '..', CT['output']['candidate']))) == os.path.normcase(PKG)
assert os.path.normcase(os.path.join(CT['output']['root'], CT['output']['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN575', '## MAIN574'])
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); COP = jl(os.path.join(WORK, 'coplanar-report.json'))
LAN = jl(os.path.join(WORK, 'landing-report.json')); VIS = jl(os.path.join(WORK, 'visibility-report.json')); RR = jl(os.path.join(WORK, 'views', 'render-report.json')); FR = jl(os.path.join(WORK, 'ship-frame.json'))
M = REP['mesh']; assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and COP['overlapsOver1mm2'] == 0 and M['openEdges'] == 0
assert sha(os.path.join(WORK, *M['fbx'].split('/'))) == M['sha256'] and all(v['verticesInside'] == 0 for v in REP['protection'].values())
B = CT['main']['budget']; assert M['triangles'] <= B['lod0TrianglesMax'] and len(M['slots']) <= B['slotsPerMeshMax'] and set(RR['views']) == {'approach-exterior', 'berth-exterior'}
MATS = {m['asset'].rsplit('/', 1)[1]: m for m in CT['materials']}
for m in CT['materials']: assert sha(m['source']['path']) == m['source']['sha256'], m['asset']
PRE = jl(os.path.join(os.path.dirname([s['path'] for s in CT['sources'] if s['path'].endswith('runtime-pad.json')][0]), 'integration-preflight.json'))   # Codex MAIN575 source preflight
RID = 'belt_mine/foundation574/rock00'
row = {'id': RID, 'mesh': M['name'], 'suggestedAsset': PRE['assetRoot'] + M['name'], 'fbx': M['fbx'], 'fbxSha256': M['sha256'], 'forcedLod': 1,
       'locationUeCm': [0.0, 0.0, 0.0], 'xAxisUe': [1.0, 0.0, 0.0], 'yAxisUe': [0.0, 1.0, 0.0], 'zAxisUe': [0.0, 0.0, 1.0], 'scale': 1.0,
       'slots': [{'index': i, 'slot': s, 'material': MATS[s]['asset'], 'materialSource': {'path': rel(MATS[s]['source']['path']), 'sha256': MATS[s]['source']['sha256']},
                  'triangles': M['slotTriangles'][s], 'uv0': u} for i, (s, u) in enumerate(zip(M['slots'], [
                      'natural shell: UV0 inside the T_W13_BeltRock RockMain chart interior rect %s px (no seam across chart borders)' % M['rockMassUvRectPx'],
                      'cut terraces / cut walls: piece-local box projection, 1600 cm per UV unit (the installed cut face period)']))],
       'triangles': M['triangles'], 'boundsCm': M['boundsCm'], 'volumeM3': M['volumeM3'],
       'collision': {'proposal': 'the closed render mesh itself is the query geometry (0 open / 0 non-manifold edges), complex-as-simple as integration-preflight.json plans; engineering decides in isolation',
                     'notAvoidanceProof': 'NoCollision is not evidence of clearance; protection distances are in joints.json / build-report.json', 'existingCollisionChanged': False}}
assembly = {'schema': 'f4-assembly/1', 'task': 'MAIN574 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
            'frame': 'site-local UE cm; location + (lx xAxis + ly yAxis + lz zAxis) over piece-local UE vertices (raw.y, raw.x, raw.z); engine adds its imported +90 yaw once (as for every installed W04 row)',
            'rows': [row], 'newTextures': 0, 'unusedContractMaterial': 'MI_W11_MineFrame (no pedestal built, see joints.json)',
            'integration': 'append this row to the isolated assembly copy only (Foundation574/integration-preflight.json: EnableOuterArtCandidate, unique belt_mine/foundation574/ ids, forcedLod 1, the one native +90 yaw); original rows untouched; the id is outside ConfigureMineRock568 old numeric list',
            'rollback': 'remove %s (and the one mesh); nothing installed is moved, edited or deleted; MAIN571 environment571.json rows stay as they are' % RID}
json.dump(assembly, open(os.path.join(WORK, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
IR = {r['row']: r for r in REP['installedRows']}
joins = [{'pair': [RID, k], 'asset': IR[k]['asset'], 'kind': 'intentional rock-to-rock join (embedded)', 'rowVerticesInsideRock': '%d / %d' % (IR[k]['rowVerticesInsideRock'], IR[k]['rowVertices'])}
         for k in sorted(IR) if IR[k]['kind'] == 'rock-to-rock join']
seats = [{'row': k, 'asset': IR[k]['asset'], 'kind': 'deck seated on the cut floor, no contact', 'minGapCm': IR[k]['minDistCm'], 'landing': LAN['items'][k]} for k in ('belt_mine/008', 'belt_mine/009')]
clear = [{'row': k, 'asset': v['asset'], 'minDistCm': v['minDistCm']} for k, v in sorted(IR.items()) if v['kind'] == 'clear']
joints = {'schema': 'f4-joints/1', 'task': 'MAIN574 backup (same package)',
          'protected': {k: v for k, v in REP['protection'].items()}, 'protectedRule': 'approach box X +-500 m / Y +-45 m / Z -5..35 m, pad box X +-70 / Y +-60 / Z -1.85..35, runtime pad (Foundation574/runtime-pad.json): 0 rock vertices inside, exact triangle distance',
          'intentionalJoins': joins, 'joinRule': 'only these rock-to-rock pairs may intersect; no equipment, road, pad or passage intersects the rock (all other rows clear, below)',
          'deckSeats': seats, 'clearRows': clear, 'coplanarOverlapsOver1mm2': COP['overlapsOver1mm2'],
          'runtimePad': {**LAN['items']['runtimePad'], 'reading': 'the pad bridges the -6 m approach channel; it rests on nothing (3.17-3.85 m below); seen through the channel notch from the +X approach as a ~2.5 px dark line at 2 km, the centre behind the ship'},
          'cutFace004': {**LAN['items']['belt_mine/004'], 'reading': 'installed cut face: its south strip sits on deck 009; the north strip overhangs the terrace 2.06-16.6 m; every sampled gap is hidden behind the new north rim from the +X approach exterior'},
          'main572Reuse': {'source': rel(CT['backup']['source']['path']), 'sha256': CT['backup']['source']['sha256'], 'reusedRows': [], 'verdict': REP['main572Connectors'],
                           'reading': 'all eight frozen MAIN572 rows intersect the mother rock (the decks now sit on rock, the S1 girders / hangers / N1 / N2 would be buried): none reused, none rebuilt'},
          'pedestals': {'built': 0, 'decision': 'none: the decks already sit on rock (76-80 % of each footprint within 10 cm, 96 % within 1 m, the rest over the channel shoulder up to 1.3 m); the only open gaps at normal distance are under the runtime pad (~2.5 px) and are not visible enough to justify parts',
                        'ifEngineeringCaptureShowsPadGap': 'first candidate: four short MI_W11_MineFrame posts under the runtime pad corners at x = +-69 m, y = +-46..59 m (outside the approach box |y| <= 45 m), from the pad underside z -2.15 m down to the channel shoulder; <= 4 instances / 2000 tris (contract backup cap); nothing inside the channel'},
          'notCovered': 'native collision, the whole-ship route sweep, rover paths and ordinary 720/1080 captures are engineering checks'}
json.dump(joints, open(os.path.join(WORK, 'joints.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'assembly.json': os.path.join(WORK, 'assembly.json'), 'joints.json': os.path.join(WORK, 'joints.json'), M['fbx']: os.path.join(WORK, *M['fbx'].split('/'))}
for v in ('approach-exterior', 'berth-exterior'):
    for s in ('before', 'after'): files['views/F4M_%s_%s.png' % (v, s)] = os.path.join(WORK, 'views', 'F4M_%s_%s.png' % (v, s))
    files['reports/F4V_%s_mask.png' % v] = os.path.join(WORK, 'F4V_%s_mask.png' % v)
for f in ('build-report.json', 'check-blender.json', 'coplanar-report.json', 'landing-report.json', 'visibility-report.json', 'ship-frame.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['f4_build.py', 'f4_frames.py', 'f4_render.py', 'f4_visibility.py', 'f4_check_bl.py', 'f4_coplanar.py', 'f4_landing.py', 'f4_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'f4_README_foundation.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-foundation-p0', 'task': 'MAIN574 main + backup (Claude)', 'attempt': '1 of 2 (stopped: the remaining limits are camera occlusion and preview light, not geometry)',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
       'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-foundation-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': {'meshes': '1 / %d' % B['meshesMax'], 'lod0Triangles': '%d / %d' % (M['triangles'], B['lod0TrianglesMax']), 'slots': '%d / %d' % (len(M['slots']), B['slotsPerMeshMax']), 'newTextures': 0},
       'cpuPairs720': '2 / %d (native approach exterior, native berth exterior; the seated cockpit frame faces away and is not rendered)' % CT['stop']['cpuPairs720Max'],
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'f4_README_foundation.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
