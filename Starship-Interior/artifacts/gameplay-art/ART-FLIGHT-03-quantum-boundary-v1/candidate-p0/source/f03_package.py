# ART-FLIGHT-03 candidate-p0 (Claude, MAIN528): data files and the freeze. Usage: python f03_package.py <work> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FLIGHT-03-quantum-boundary-main528.json'); CON_SHA = 'afc381c257fa8321e53272e18f904170120a3adc87b8f5b9fe07d281f8990a25'; assert sha(CON) == CON_SHA, 'MAIN528 contract changed'
CT = jl(CON); PKG = os.path.join(GA, 'ART-FLIGHT-03-quantum-boundary-v1', 'candidate-p0'); DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True)
PJ = jl(os.path.join(W, 'projection.json')); FJ = jl(os.path.join(W, 'framing.json'))
assert PJ['boundsCheck']['maxAbsErrorCm'] < 0.01 and FJ['cameraModelCheck']['errorPx'] < 10 and all(v['fits5pct'] for v in FJ['recommendation']['boundsAtTheThreeRecordedDirections'])
srcs = {'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FLIGHT-03-quantum-boundary-main528.json', 'sha256': CON_SHA},
        'sources': [{'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']} for s in CT['sources']],
        'alsoRead': [{'path': PJ['meshes'][m]['file'], 'sha256': PJ['meshes'][m]['sha256']} for m in PJ['meshes']] + [{'path': FJ['hull']['fbx'], 'sha256': FJ['hull']['sha256']}]}
assert all(s['matchesContract'] for s in srcs['sources'])
json.dump(srcs, open(os.path.join(DATA, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
nat = {'schema': 'f03-native-fields/1', 'frame': 'quantum-exterior (cruise, same camera X=-418.193 Y=-2468.894 Z=2025.978, P=-36.122185 Y=80.386227, FOV 52, HUD as normal)',
       'fields': ['AWayfarerFlightVisuals world transform; Fx[2] (SM_FX_QuantumSheath) and Fx[3] (SM_FX_CruiseStreaks) component world transforms',
                  'FlightEffectMasks() rectangles of that frame (normalized) and the viewport size',
                  'SceneDepth (or the camera-ray hit component and distance) at pixels (960, 200), (983, 200), (1440, 260), (1475, 260), (1200, 230), (600, 300)',
                  'world-reference plan: BackgroundDepthCm, visible bodies and their card transforms; PlanetSurfaceCandidate present?, its BackgroundDepthCm()'],
       'decision': {'B and C are depth clipping': 'depth < 1e7 cm at (983, 200) and (1200, 230) while >= 1e7 cm at (960, 200) and (1475, 260)', 'B is a HUD mask': '(983, 200) lies inside one returned rectangle',
                    'A is the sheath outline': 'the projected outline with the captured Fx[2] transform stays within ~20 px of y = 0.083 x + 63.8'}}
json.dump(nat, open(os.path.join(DATA, 'native-fields-to-capture.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'data/projection.json': os.path.join(W, 'projection.json'), 'data/framing.json': os.path.join(W, 'framing.json'), 'data/sources.json': os.path.join(DATA, 'sources.json'), 'data/native-fields-to-capture.json': os.path.join(DATA, 'native-fields-to-capture.json')}
for n in ('F03_quantum-exterior_projection.png', 'F03_quantum-exterior_edges.png'):
    p = os.path.join(W, n); assert Image.open(p).size == (1920, 1080); files['views/' + n] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('f03_project.py', 'f03_framing.py', 'f03_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-f03.md')}
man = {'package': 'ART-FLIGHT-03-quantum-boundary-v1/candidate-p0', 'task': 'MAIN528 quantum exterior hard-boundary diagnosis (read-only) + backup C03 exterior framing', 'contract': srcs['contract'], 'dispatch': TOP,
       'newAssets': 0, 'unrealWrites': False, 'images': 2, 'attempt': '1 of 2', 'ranking': ['A = quantum sheath outline (projected, -3.7 px mean)', 'B = not mesh / not visible HUD; depth clipping most likely, unverified', 'C = depth clipping most likely (background changes on the same line), unverified'],
       'framing': FJ['recommendation']['change'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-f03.md')); print('F03_PACKAGE_OK', n, 'files SHA256SUMS', s)
