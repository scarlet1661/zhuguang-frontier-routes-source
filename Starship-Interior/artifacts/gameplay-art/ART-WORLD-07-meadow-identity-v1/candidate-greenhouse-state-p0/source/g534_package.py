# ART-WORLD-07 candidate-greenhouse-state-p0 (Claude, MAIN534): state bindings + freeze. The visibility gate (g534_gate.py) found no useful existing
# view of label text_wpart_02322 or of the bay-3 roof strips, so per the contract stop rule NO glyph mesh, FBX or inspection board is produced; this
# package carries the gate evidence, the state -> asset / material bindings (label assets marked not produced) and the backup observation point.
# Usage: python g534_package.py <work root with gate.json + on-foot-points.json> "<accepted top heading prefix>"
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-greenhouse-state-main534.json'); CON_SHA = '17bc77dc3ecd390702aa283f97277e170d40cc683642d35ddc1dff641a8bad98'; assert sha(CON) == CON_SHA, 'MAIN534 contract changed'
CT = jl(CON); PKG = os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-greenhouse-state-p0'); D = os.path.join(R, 'data'); os.makedirs(D, exist_ok=True)
GATE = jl(os.path.join(R, 'gate.json')); V = GATE['views']; assert GATE['contract'] == CON_SHA
useful = V['arrival_840']['framesLabelUnblocked'] + V['on_foot']['pointsLabelUnblocked'] + V['docked_default_orbit_c03']['label']['unblocked'] + V['docked_record_final_k01']['label']['unblocked'] + GATE['backSide']['onFootUnblockedBackSamples'] + GATE['backSide']['arrivalUnblockedBackSamples']
roofs_seen = V['arrival_840']['framesRoofUnblocked'] + V['on_foot']['pointsRoofUnblocked'] + V['docked_default_orbit_c03']['roofUnblocked'] + V['docked_record_final_k01']['roofUnblocked']
assert useful == 0 and roofs_seen == 0, 'gate passed somewhere - this package is the stop branch only'
assert GATE['controls']['eye20cmInFrontOfLabel'].startswith('27 / 27') and GATE['controls']['hangarEyeToWarehouseDoor'].startswith('1 / 1')
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['inputs']]; assert all(s['matchesContract'] for s in srcs)
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-greenhouse-state-main534.json', 'sha256': CON_SHA}, 'inputs': srcs,
           'alsoRead': {'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx': sha(os.path.join(GA, 'ART-SHIP-C03-playable-v1', 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx')),
                        'Starship-Unreal-Lab/Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json': sha(os.path.join(LAB, 'Automation', 'Evidence', 'World262-20261031', 'runtime-20261031-140854-716984e2', 'world262-native.json')),
                        'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp': sha(os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerCharacter.cpp')),
                        'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerCharacter.h': sha(os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Public', 'WayfarerCharacter.h'))}},
          open(os.path.join(D, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
GH = jl(os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-wall-skins-p0', 'backup', 'greenhouse-map.json')); ROWS = {r['id']: r for r in GH['parts']}
MI = {k: {'path': v, 'file': 'Starship-Unreal-Lab/Content' + v.replace('/Game', '', 1) + '.uasset'} for k, v in CT['main']['roofMaterials'].items()}
for v in MI.values(): v['sha256'] = sha(os.path.join(GAME, *v['file'].split('/')))
root = CT['main']['label']['assetRootProposal']
bind = {'schema': 'g534-state-bindings/1', 'stateField': CT['main']['stateField'],
        'gate': {'passed': False, 'reason': 'no useful existing view: label 0 unblocked samples and bay-3 roofs 0 unblocked samples from the docked default orbit, the MAIN262 final docked frame, all 840 arrival frames and 1098 on-foot points (data/gate.json)',
                 'consequence': 'per the contract stop rule the three glyph meshes, their FBX and the three-state inspection board were NOT produced; the sign was not moved and no camera, path or collision was touched'},
        'states': [{'phase': s['phase'], 'title': s['title'], 'status': s['status'], 'labelAsset': root + s['asset'], 'labelAssetProduced': False,
                    'roof': s['roof'], 'roofMI': MI[s['roof']]['path'], 'roofMIsha256': MI[s['roof']]['sha256']} for s in CT['main']['states']],
        'missingOrUnknown': {'labelVisible': CT['main']['missingOrUnknown']['labelVisible'], 'roof': 'keep the exported baseline = dim (%s, the baked shortage state); do not infer recovery' % MI['dim']['path']},
        'roofs': [{'id': r, 'nativeMesh': ROWS[r]['nativeMesh'], 'nativeMeshSha256': ROWS[r]['nativeMeshFile']['sha256'], 'slot0Baseline': ROWS[r]['nativeMI'], 'baselineMIsha256': ROWS[r]['nativeMIFile']['sha256'], 'fbx': ROWS[r]['fbx']} for r in [x['id'] for x in CT['main']['roofs']]],
        'label': {'id': CT['main']['label']['source']['id'], 'bakedText': CT['main']['label']['source']['text'], 'nativeMI': CT['main']['label']['material'], 'witness': GATE['labelWitness'], 'enclosure': GATE['enclosure']},
        'note': 'the roof mapping reuses only the two existing MIs (0 new materials); it is recorded so engineering has the full table, but no existing position sees the roofs either, so switching them now gives no player-visible change',
        'rollback': CT['main']['label']['rollback'], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(bind, open(os.path.join(D, 'state-bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
bk = {'schema': 'g534-observation-point/1', 'task': CT['backup']['task'], **GATE['backup'],
      'limits': {'label': 'no point of the berth footprint (HangarFloor / WarehouseFloor, 1098 points) has a line of sight to the front of the label; the best candidate below would frame it at 64.7 px tall (status line about 32 px) only if wpart_01855 / wpart_01801 were not there',
                 'roof3': 'no point sees any of the 32 roof samples (either side); from the best point the strips are 90 deg to the side at +29 deg pitch, behind the same side wall wpart_01801',
                 'notUseful': 'reported honestly as the least-blocked point, not as a useful view'},
      'rules': {'eye': 'WayfarerCharacter.cpp: CrewCamera (0, 0, 76) on the capsule (feet + 92), FOV 76, pitch clamp +-77', 'door': 'WayfarerWorld::Advance opens WarehouseDoor 550 cm when feet local Y > 2180 and |X| < 365'}, 'renders': 0}
os.makedirs(os.path.join(R, 'backup'), exist_ok=True); json.dump(bk, open(os.path.join(R, 'backup', 'observation-point.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'data/gate.json': os.path.join(R, 'gate.json'), 'data/on-foot-points.json': os.path.join(R, 'on-foot-points.json'), 'data/state-bindings.json': os.path.join(D, 'state-bindings.json'),
         'data/sources.json': os.path.join(D, 'sources.json'), 'backup/observation-point.json': os.path.join(R, 'backup', 'observation-point.json')}
files |= {'source/' + f: os.path.join(HERE, f) for f in ('g534_gate.py', 'g534_package.py', 'w07c_scene.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-g534.md')}
man = {'package': 'ART-WORLD-07-meadow-identity-v1/candidate-greenhouse-state-p0', 'task': 'MAIN534 greenhouse recovery-state sign: visibility gate FAILED -> stop branch (no glyph meshes); state bindings + backup observation point', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP,
       'gate': {'passed': False, 'labelUnblocked': 0, 'roofUnblocked': 0, 'arrivalFrames': 840, 'onFootPoints': 1098}, 'attempts': '0 of 2 (no mesh attempt; stopped at the gate)', 'images': 0, 'newTriangles': 0, 'newTextures': 0, 'newMaterials': 0, 'newCollision': 0,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-g534.md')); print('G534_PACKAGE_OK', n, 'files SHA256SUMS', s)
