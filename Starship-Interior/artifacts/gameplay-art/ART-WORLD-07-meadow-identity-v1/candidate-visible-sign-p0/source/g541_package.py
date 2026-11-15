# ART-WORLD-07 candidate-visible-sign-p0 (Claude, MAIN541): assembly / phase mapping + freeze. Usage: python g541_package.py <work root> "<accepted top prefix>"
# <work root>: gate.json (g541_gate.py), glyphs.json (g541_glyphs_bl.py), a1/ (g541_build.py fbx + build-report.json, views/ from g541_board.py), strokes.json (g541_strokes.py).
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
TOP = F.guard_top(LAB, (ACCEPT,))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-greenhouse-sign-main541.json'); CT = jl(CONP); CON_SHA = sha(CONP)
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['sources']]; assert all(s['matchesContract'] for s in srcs), srcs
GATE = jl(os.path.join(R, 'gate.json')); B = jl(os.path.join(R, 'a1', 'build-report.json')); ST = jl(os.path.join(R, 'strokes.json')); assert GATE['passed'] and B['totalTriangles'] <= 6000
also = {p: sha(os.path.join(GAME, *p.split('/'))) for p in ('Starship-Unreal-Lab/SourceData/RuntimeWorld/FBX/batch_021.fbx', 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx',
        'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p14-lift-material/fbx/SM_C03_CargoLift_Carriage.fbx', 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p7-exterior-material/fbx/SM_C03_CargoDoor_Aft.fbx',
        'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p7-exterior-material/fbx/SM_C03_CargoDoor_Fore.fbx', 'Starship-Unreal-Lab/Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json',
        'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-greenhouse-state-main534.json')}
os.makedirs(os.path.join(R, 'data'), exist_ok=True)
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-visible-greenhouse-sign-main541.json', 'sha256': CON_SHA}, 'sources': srcs, 'alsoRead': also}, open(os.path.join(R, 'data', 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ROOT = '/Game/Wayfarer/Meadow541/GreenhouseSign/'; MI = 'Starship-Unreal-Lab/Content/Wayfarer/Runtime/World/Materials/MI_label_wpart_02322.uasset'; FONT = 'Starship-Unreal-Lab/SourceData/RuntimeWorld/NotoSansSC.ttf'
M = B['meshes']; CP = CT['main']['copy']
mapping = {'schema': 'g541-state-mapping/1', 'stateField': 'economy.frontier.phase',
           'assets': {k: {'asset': ROOT + m['asset'], 'fbx': m['fbx'], 'fbxSha256': m['sha256'], 'text': m['text'], 'triangles': m['triangles']} for k, m in M.items()},
           'assembly': {'actor': 'one new actor (or scene component) at the common origin; four StaticMeshComponents, each at relative transform identity', 'commonOriginWorldCm': B['assembly']['commonOriginWorldCm'], 'commonOriginBerthCm': B['assembly']['commonOriginBerthCm'],
                        'import': 'same convention and import settings as the RuntimeWorld batch labels (text_wpart_02322): world UE cm = origin + diag(100, -100, 100) . raw, node Lcl Rotation (0, 0, 180) only; no extra rotation or unit scale',
                        'axisWitness': B['assembly']['axisWitness'], 'frontNormalWorld': [0, -1, 0], 'textRightWorld': [-1, 0, 0], 'wallGapCm': B['assembly']['wallGapCm'], 'parentHint': 'world/meadow frame (the frame that carries text_wpart_02322, node wpart_01463), so it moves with the station',
                        'material': {'slot0': '/Game/Wayfarer/Runtime/World/Materials/MI_label_wpart_02322', 'sha256': sha(os.path.join(GAME, *MI.split('/')))}, 'font': {'path': FONT, 'sha256': sha(os.path.join(GAME, *FONT.split('/'))), 'name': B['glyphs']['font']},
                        'castShadow': False, 'collision': 'none (no collision primitives in the FBX; import / component collision off)', 'blocksPawn': False, 'blocksCamera': False},
           'visibility': {'shortage': ['Title', 'Shortage'], 'restoring': ['Title', 'Restoring'], 'recovered': ['Title', 'Recovered'], 'missingOrUnknown': []},
           'copy': CP, 'rule': 'switch visibility only on a phase change, initial load and reload; exactly one status mesh visible with the title; nothing visible when the phase is missing or unknown',
           'unchanged': ['old label text_wpart_02322 (stays behind the wall, as built)', 'bay-3 roofs wpart_02281-02284 and their MIs', 'wall wpart_01855 and every station part', 'ship / mechanisms, camera, paths, collision, economy, saves'],
           'rollback': 'remove (or hide) the four new components / assets under %s; no shared asset, material or source file was modified' % ROOT,
           'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(mapping, open(os.path.join(R, 'data', 'state-mapping.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
board = os.path.join(R, 'a1', 'views', 'W07S_greenhouse-sign_states_720.png'); assert Image.open(board).size == (1280, 720)
files = {('fbx/%s.fbx' % m['asset']): os.path.join(R, 'a1', 'fbx', m['asset'] + '.fbx') for m in M.values()}
for k, m in M.items(): assert sha(files['fbx/%s.fbx' % m['asset']]) == m['sha256']
files |= {'data/state-mapping.json': os.path.join(R, 'data', 'state-mapping.json'), 'data/build-report.json': os.path.join(R, 'a1', 'build-report.json'), 'data/gate.json': os.path.join(R, 'gate.json'),
          'data/board.json': os.path.join(R, 'a1', 'views', 'W07S_greenhouse-sign_states_720.json'), 'data/sources.json': os.path.join(R, 'data', 'sources.json'), 'views/W07S_greenhouse-sign_states_720.png': board,
          'backup/stroke-budget.json': os.path.join(R, 'strokes.json'), 'source/glyphs.json': os.path.join(R, 'glyphs.json')}
files |= {'source/' + f: os.path.join(HERE, f) for f in ('g541_gate.py', 'g541_glyphs_bl.py', 'g541_build.py', 'g541_board.py', 'g541_strokes.py', 'g541_package.py', 'w07c_scene.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-g541.md')}
man = {'package': 'ART-WORLD-07-meadow-identity-v1/candidate-visible-sign-p0', 'task': 'MAIN541 visible third-greenhouse status sign on wpart_01855: deployed-pose gate passed, 4 flat glyph meshes; backup stroke budget', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP,
       'gate': {'passed': True, 'views': [v['unblocked'] for v in GATE['views']]}, 'triangles': {k: m['triangles'] for k, m in M.items()} | {'total': B['totalTriangles']}, 'attempt': '1 of 2', 'images': 1,
       'newTextures': 0, 'newMaterials': 0, 'collision': 0, 'castShadow': False, 'backup': {'belowThreshold': '%d / %d' % (ST['belowThreshold']['count'], ST['belowThreshold']['of']), 'strokeCm': ST['strokeCmRange']},
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-visible-sign-p0'), files, man, os.path.join(HERE, 'README-g541.md')); print('G541_PACKAGE_OK', n, 'files SHA256SUMS', s)
