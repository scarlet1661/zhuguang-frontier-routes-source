# ART-SHIP-C03 candidate-p11-cabin-lighting (Claude, MAIN480): packaging. No asset is copied; evidence and sources are referenced by path + SHA.
# Usage: python p11_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p11-cabin-lighting' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p11-cabin-lighting' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cabin-lighting-main480.json'); CSHA = sha(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-12 (MAIN480, Codex: P7 / P8 capture follow-up; author tasks come by chat + cabin-lighting-main480 contract) - scope as the contract.
assert top.startswith('## MAIN480'), 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in (('candidate-p7-exterior-material', 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'), ('candidate-p8-interior-material', 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'),
                ('candidate-p9-gear-material', '10b9936cf360891feb4b7dc822fb33a91ff96acb1b233920c423c47d9022415d'), ('candidate-p10-plume-fit', 'c5c52ee898be0deaaa22b8b70ad8097509e28c7c68a6f65105b7d4e8d9c29a18')):
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p11.json')); assert CK['passed'] == CK['total'] == 10; LAY = jl(os.path.join(W, 'lighting-layout.json')); SM = jl(os.path.join(W, 'source-map.json')); assert SM['contract']['sha256'] == CSHA
for d in ('data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in ('lighting-layout.json', 'source-map.json', 'door-chip-review.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
shutil.copyfile(os.path.join(W, 'check-p11.json'), os.path.join(BLD, 'reports', 'check-p11.json'))
for f in ('plan.png', 'sections.png'): Image.open(os.path.join(W, f)).verify(); shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'views', f))
SRCF = ['p11_layout.py', 'p11_draw.py', 'p11_door.py', 'p11_package.py', 'k6_fbxio.py', 'README-p11.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p11.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p11-cabin-lighting', 'task': 'MAIN480: C-03 cabin lighting layout (service aisle, two cooling service faces, boarding entry, helm) reusing the K-01 cabin light presets; backup: read-only P7 door-chip review',
    'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cabin-lighting-main480.json', 'sha256': CSHA}, 'lights': len(LAY['lights']), 'fixtureGap': SM['fixtureMeshesSearched']['gap'], 'checks': '%d/%d' % (CK['passed'], CK['total']),
    'views': {'files': ['views/plan.png', 'views/sections.png'], 'kind': 'placement diagrams drawn from the frozen geometry; no render, no brightness claim'}, 'revisions': {'used': 1, 'limit': 2, 'what': 'cooling task lamps moved from the bay-roof lip (Z 204) to the aisle ceiling at Y 140: crouching eyes saw them mirrored in the cooling screens'},
    'changedAssets': 0, 'engineering': ['spawn the ten lights from data/lighting-layout.json on the C-03 vessel actor (ship cm), read with the existing WayfarerLighting conversion', 'brightness / exposure calibration in real lighting, Shipping captures'],
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P11_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
