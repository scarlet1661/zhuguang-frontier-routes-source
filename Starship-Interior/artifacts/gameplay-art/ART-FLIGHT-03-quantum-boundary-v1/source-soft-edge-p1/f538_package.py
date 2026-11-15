# ART-FLIGHT-03 candidate-soft-edge-p1 (Claude, MAIN538): freeze. Usage: python f538_package.py <work root> "<accepted top heading prefix>"
# <work root> holds shader/ (f538_shader.py), a1/ (f538_board.py), 0.25 / 0.35 / 0.50 projection npz summary in a1/board-metrics.json, mount.json (g538_mount.py).
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FLIGHT-03-soft-edge-main538.json'); CT = jl(CON); CON_SHA = sha(CON)
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['sources']]; assert all(s['matchesContract'] for s in srcs), srcs
also = ['Starship-Unreal-Lab/Automation/Evidence/Quantum537/terminal/shipping/720/phase-108.json', 'Starship-Unreal-Lab/Automation/Evidence/Quantum537/terminal/shipping/720/quantum-exterior.png',
        'Starship-Unreal-Lab/Automation/Evidence/Quantum537/terminal/shipping/720/quantum-cockpit.png', 'Starship-Unreal-Lab/Tools/FlightVisuals237-materials.py',
        'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1/fbx/SM_FX_QuantumSheath.fbx', 'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1/textures/T_FX_SheathFlow.png',
        'Starship-Unreal-Lab/Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json', 'Starship-Unreal-Lab/SourceData/RuntimeWorld/NotoSansSC.ttf']
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FLIGHT-03-soft-edge-main538.json', 'sha256': CON_SHA}, 'sources': srcs, 'alsoRead': {p: sha(os.path.join(GAME, *p.split('/'))) for p in also}},
          open(os.path.join(R, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
SH = jl(os.path.join(R, 'shader', 'shader.json')); MET = jl(os.path.join(R, 'a1', 'board-metrics.json')); MO = jl(os.path.join(R, 'mount.json'))
assert SH['proposal']['changedLines'] == [2] and SH['curve']['newWeightAtSilhouette'] == 0 and all(t['factorFinite'] and t['factorIn01'] for t in SH['boundedChecks'])
assert MET['exterior']['edgeStepAfter'] < MET['exterior']['edgeStepBefore'] and MET['cockpit']['energyKept'] > .99 and MO['verdict'] == 'pass'
board = os.path.join(R, 'a1', 'F03S_soft-edge_board.png'); assert Image.open(board).size == (2560, 1860)
files = {'data/shader.json': os.path.join(R, 'shader', 'shader.json'), 'data/M_FX_Sheath_custom_before.hlsl': os.path.join(R, 'shader', 'M_FX_Sheath_custom_before.hlsl'),
         'data/M_FX_Sheath_custom_after.hlsl': os.path.join(R, 'shader', 'M_FX_Sheath_custom_after.hlsl'), 'data/M_FX_Sheath_custom.diff': os.path.join(R, 'shader', 'M_FX_Sheath_custom.diff'),
         'data/board-metrics.json': os.path.join(R, 'a1', 'board-metrics.json'), 'data/curve-candidates.json': os.path.join(R, 'curve-candidates.json'), 'data/sources.json': os.path.join(R, 'sources.json'),
         'views/F03S_soft-edge_board.png': board, 'backup/greenhouse-sign-mount.json': os.path.join(R, 'mount.json')}
files |= {'source/' + f: os.path.join(HERE, f) for f in ('f538_project.py', 'f538_board.py', 'f538_shader.py', 'g538_mount.py', 'f538_package.py', 'w07c_scene.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-f538.md')}
man = {'package': 'ART-FLIGHT-03-quantum-boundary-v1/candidate-soft-edge-p1', 'task': 'MAIN538 quantum sheath soft edge (one Custom-code line) + backup greenhouse sign mount on wpart_01855', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP,
       'shader': {'material': SH['material'], 'changedLines': 1, 'C1': SH['proposal']['C1'], 'baselineCodeSha256': SH['baseline']['codeSha256'], 'proposalCodeSha256': SH['proposal']['codeSha256'], 'assetSha256AtBaseline': SH['assetSha256AtBaseline']},
       'board': {'edgeStep': [MET['exterior']['edgeStepBefore'], MET['exterior']['edgeStepAfter']], 'exteriorEnergyKept': MET['exterior']['energyKept'], 'cockpitEnergyKept': MET['cockpit']['energyKept']},
       'backup': {'verdict': MO['verdict'], 'centreBerthCm': MO['rectangle']['centreBerthCm'], 'sizeCm': [MO['rectangle']['widthCm'], MO['rectangle']['heightCm']]},
       'attempt': '1 of 2', 'images': 1, 'newTextures': 0, 'newMeshes': 0, 'newParameters': 0, 'unrealWrites': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(os.path.join(GA, 'ART-FLIGHT-03-quantum-boundary-v1', 'candidate-soft-edge-p1'), files, man, os.path.join(HERE, 'README-f538.md')); print('F538_PACKAGE_OK', n, 'files SHA256SUMS', s)
