# ART-WORLD-07 proposal-p0 (Claude, MAIN530): scope.json and the freeze (no images: GreenhouseA is invisible at every historical frame).
# Usage: python w07_package.py <work> "<accepted top heading prefix>"
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-meadow-identity-main530.json'); CON_SHA = 'f3a01840441904f76eba9f333cc23be22f2f86aaa16295eeedc2cd6e0127c8b8'; assert sha(CON) == CON_SHA, 'MAIN530 contract changed'
CT = jl(CON); PKG = os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'proposal-p0'); DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True)
VIS, CAM, UV, BUD = (jl(os.path.join(W, n)) for n in ('visibility.json', 'camera.json', 'units-visible.json', 'budget.json'))
assert all(v['targetVerticesInFrame'] == 0 for v in VIS['keyframes'].values()) and VIS['sweep']['framesWithAnyTargetVertexInView'] == 0
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['inputs']]
assert all(s['matchesContract'] for s in srcs)
scope = {'schema': 'w07-scope/1', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-meadow-identity-main530.json', 'sha256': CON_SHA}, 'sources': srcs,
         'historicalCameraRecord': {'keyframes': 'ART-WORLD-02 staging-p1 data/keyframes.json', 'native': VIS.get('historical')},
         'installedAssetMapping': {u['unit']: {'nativePaths': [CT['nativeAssetPrefix'] + u['unit'] + '_LOD%d' % l['lod'] for l in u['lods']], 'slots': u['slots'], 'pivotUeCm': u['pivotUeCm'], 'trianglesByLod': [l['triangles'] for l in u['lods']]} for u in CT['baselineUnits']},
         'coordinateRule': CT['coordinateRule'], 'decision': 'STOP before render: GreenhouseA has 0 vertices in every historical native frame (5 keyframes, 840 arrival frames); no CPU pair, 0 attempts used',
         'visibleInNormalFrames': UV['frames'], 'requiredEngineeringCamera': CAM['recommended'],
         'proposalIfConfirmed': {'unit': 'SM_W02_Meadow_GreenhouseA_Glass', 'slot': 'MI_AGP006_GreenhouseGlass', 'change': 'private material instance of the same parent for this unit only + one <= 512 px crop-row / grow-light mask (rows >= 2 m wide and apart, shared by LOD0-2, UV0 box 4 m per unit)',
                                 'unchanged': ['GreenhouseA opaque slots HullPanel / StructureDark / PaintGreen', 'GreenhouseA_Mirrors', 'all geometry, collision, silhouette, LODs', 'GreenhouseB and every protected item in the contract'],
                                 'budgetDelta': {'triangles': 0, 'fbx': 0, 'materialInstances': 1, 'textures': 1, 'textureMBApprox': 0.25}, 'gate': 'engineering confirmation + a capture that shows GreenhouseA at a reachable view; otherwise no production'},
         'engineeringQuestion': 'GreenhouseA is not seen in the current-default approach / berth frames (only Habitation is); GreenhouseB shows in the proposed chase frame (~13.6k px) and its mirrors at minimum boom. Keep GreenhouseA as the segment, or open B / Habitation in a new contract?',
         'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(scope, open(os.path.join(DATA, 'scope.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'data/scope.json': os.path.join(DATA, 'scope.json'), 'data/visibility.json': os.path.join(W, 'visibility.json'), 'data/camera.json': os.path.join(W, 'camera.json'), 'data/units-visible.json': os.path.join(W, 'units-visible.json'), 'backup/lod-budget.json': os.path.join(W, 'budget.json')}
files |= {'source/' + f: os.path.join(HERE, f) for f in ('w07_visibility.py', 'w07_camera.py', 'w07_units_visible.py', 'w07_budget.py', 'w07_package.py', 'w6_freeze.py', 'README-w07.md')}
man = {'package': 'ART-WORLD-07-meadow-identity-v1/proposal-p0', 'task': 'MAIN530 meadow greenhouse agricultural identity proposal + backup LOD material / pixel budget', 'contract': scope['contract'], 'dispatch': TOP,
       'decision': scope['decision'], 'images': 0, 'attempts': 0, 'newFbx': 0, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-w07.md')); print('W07_PACKAGE_OK', n, 'files SHA256SUMS', s)
