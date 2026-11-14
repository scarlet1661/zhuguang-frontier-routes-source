# ART-SHIP-C03 candidate-p19-boarding-loading-detail (Claude, MAIN512): replacement / rollback index and the freeze. Usage: python p19_package.py <work> "<top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, ACCEPT = sys.argv[1], sys.argv[2]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-boarding-loading-detail-main512.json'); assert sha(CONTRACT) == '542f9c8f8e0560443b2bc2d65b66f8a5af62b35575bb5b9c11d9a1006e4e25e3'; CT = jl(CONTRACT)
B = jl(CT['runtimeBinding']['path']); MESHP = {m['id']: m['path'] for m in B['scene']['meshes']}; MECHB = {m['id']: m for m in B['scene']['mechanisms']}   # the file changed after the contract (14:17): verify our entries
BIND = {'contractSha256': CT['runtimeBinding']['sha256'], 'currentSha256': sha(CT['runtimeBinding']['path']),
        'pathsSame': all(MESHP[s['name']] == s['runtimeBinding']['path'] for s in CT['sources']), 'parentsSame': all(B['scene']['parents'].get(n, 'ship') == p for n, p in CT['movingBaseline']['parents'].items()),
        'mechanismsSame': all(all(MECHB[k].get(f) == v[f] for f in v) for k, v in CT['movingBaseline']['mechanisms'].items()), 'liftSupportsSame': B['scene']['liftSupports'] == CT['movingBaseline']['liftSupports']}
assert BIND['pathsSame'] and BIND['parentsSame'] and BIND['mechanismsSame'] and BIND['liftSupportsSame'], BIND
FR = jl(os.path.join(W, 'fbx-report.json')); CK = jl(os.path.join(W, 'check-p19.json')); assert CK['passed'] == CK['total'] and not CK['errors']
PKG = os.path.join(SHIP, 'candidate-p19-boarding-loading-detail'); DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True)
MAT = {'SM_C03_AirlockStair': 'MI_C03_Stair_mat_0028 (P13, Inspection483)', 'SM_C03_AirlockStair_Lower': 'MI_C03_Stair_mat_0003 (P13, Inspection483)'}
idx = {'schema': 'c03-p19-replacement-index/1', 'rule': 'only the six changed FBX are delivered; every other part is the installed asset (path + SHA from the contract)', 'parts': {}}
for s in CT['sources']:
    n = s['name']; ch = n in FR
    idx['parts'][n] = {'action': 'replace' if ch else 'reuse (unchanged)', 'parent': CT['movingBaseline']['parents'][n], 'slots': s['slots'], 'material': MAT.get(n, 'installed P14 lift / shared support MI on ' + '/'.join(s['slots'])),
                       'installed': {'unrealPath': s['runtimeBinding']['path'], 'uasset': s['installed']}, 'source': s['source'],
                       'new': {'fbx': 'fbx/%s.fbx' % n, 'sha256': FR[n]['sha256'], 'triangles': FR[n]['triangles'], 'suggestedIsolationPath': '/Game/Wayfarer/Inspection512/C03Boarding/' + n} if ch else None,
                       'rollback': 'keep / point back to the installed asset %s, or re-import %s by SHA' % (s['runtimeBinding']['path'], os.path.basename(s['source']['path'])) if ch else 'nothing to roll back',
                       'sweep': 'new faces inside the old cells: swept volume inside the old one at every t (exact containment)' if ch else 'unchanged'}
idx['transforms'] = 'node transforms, pivots, parents, partTransforms, liftSupports and timing unchanged'; idx['installedBindings'] = BIND
json.dump(idx, open(os.path.join(DATA, 'replacement-index.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump(jl(os.path.join(HERE, 'attempts-p19.json')), open(os.path.join(DATA, 'attempts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/%s.fbx' % n: os.path.join(W, 'fbx', n + '.fbx') for n in FR if not n.startswith('_')}
for n, p in files.items(): assert sha(p) == FR[os.path.basename(n)[:-4]]['sha256']
files |= {'data/replacement-index.json': os.path.join(DATA, 'replacement-index.json'), 'data/attempts.json': os.path.join(DATA, 'attempts.json'), 'reports/check-p19.json': os.path.join(W, 'check-p19.json'), 'reports/fbx-report.json': os.path.join(W, 'fbx-report.json'),
          'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/fbx-report-attempt1-six-parts.json': os.path.join(W, 'fbx-report-attempt1-six-parts.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p19_lift_deck.blend': os.path.join(W, 'blend', 'C03_p19_lift_deck.blend')}
for vn in ('boarding', 'lift-ground', 'lift-deck'):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P19_%s_%s.png' % (vn, st)); assert Image.open(p).size == (1280, 720); files['views/C03P19_%s_%s.png' % (vn, st)] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p19_build.py', 'p19_render.py', 'p19_diff.py', 'p19_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p19.json', 'README-p19.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p19-boarding-loading-detail', 'task': 'MAIN512 phase 4: boarding / loading machinery detail - platform rolled edge and bottom step, hinge knuckles on the three flaps; stair proposal withdrawn (no gain at the contract boarding camera); supports and carriage unchanged (no room in the approved swept space)',
       'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-boarding-loading-detail-main512.json', 'sha256': sha(CONTRACT)}, 'dispatch': TOP, 'netTrianglesLOD0': FR['_total']['net'], 'totalAllStages': FR['_total']['net'] + 4398,
       'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempt': jl(os.path.join(HERE, 'attempts-p19.json'))['adopted'], 'views': '3 pairs x 720p (contract cameras), Cycles CPU 4 threads, 64 samples', 'lightingEvidence': CT['closedIssues']['lightingEvidence'],
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s_, n_ = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p19.md')); print('P19_PACKAGE_OK', n_, 'files SHA256SUMS', s_)
