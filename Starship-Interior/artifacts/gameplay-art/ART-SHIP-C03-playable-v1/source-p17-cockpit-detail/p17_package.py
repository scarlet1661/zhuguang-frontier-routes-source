# ART-SHIP-C03 candidate-p17-cockpit-detail (Claude, MAIN510): data files (changed parts, bindings, rollback) and the freeze. Usage: python p17_package.py <work>
import sys, os, json
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p17_common as C, w6_freeze as F
W = sys.argv[1]; PKG = os.path.join(C.SHIP, 'candidate-p17-cockpit-detail'); jl = C.jl
TOP = F.guard_top(C.LAB, ('## MAIN510',))      # read 2026-11-14 13:14: MAIN510 section and ART-SHIP-C03-cockpit-detail-main510.json
assert C.sha(C.CONTRACT) == C.CONTRACT_SHA
FR = jl(os.path.join(W, 'fbx-report.json')); CK = jl(os.path.join(W, 'check-p17.json')); assert CK['passed'] == CK['total'] and not CK['errors']
assert C.sha(os.path.join(W, 'fbx', C.MESH + '.fbx')) == FR['sha256']
DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True); P8B = jl(os.path.join(C.P8, 'data', 'bindings.json'))
pcs = {p: dict(v, additions=[k for k in v['parts'] if k != 'shell'], omissions='the old box faces of this piece; no bottom faces on the flight deck') for p, v in FR['pieces'].items() if not v.get('kept')}
cp = {'schema': 'c03-p17-changed-parts/1', 'units': 'UE cm', 'mesh': C.MESH, 'source': {'path': FR['source'], 'sha256': FR['sourceSha256']}, 'fbx': {'path': 'fbx/SM_C03_Interior.fbx', 'sha256': FR['sha256']},
      'triangles': FR['triangles'], 'net': FR['netTriangles'], 'keptPieces': [p for p, v in FR['pieces'].items() if v.get('kept')], 'keptFacesValueEqual': FR['keptFacesValueEqual'], 'changedPieces': pcs,
      'slotChange': 'the 15 old support faces were on mat_0003 (shared MI_mat_0003, with the screens); the rebuilt supports are on mat_0028 (MI_C03_Interior_mat_0028, P8 atlas). mat_0003 now carries exactly the 18 screen-box faces.'}
json.dump(cp, open(os.path.join(DATA, 'changed-parts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
bd = {'schema': 'c03-p17-bindings/1', 'rule': 'no new slot, material instance or texture; SM_C03_Interior keeps its slot names / order and the installed instances', 'slots': P8B['meshes'][C.MESH]['slots'],
      'textures': P8B['textures'], 'swatches': FR['swatches'], 'densityTexelPerCm': C.DENSITY, 'roles': {'riser': 'console shell', 'metal': 'end caps, supports, floor plate, cushion edge step, neck post', 'pad': 'toe space, anchor pockets', 'seat': 'cushion, back, headrest', 'deck': 'pedestal'},
      'importSettings': P8B['importSettings']}
json.dump(bd, open(os.path.join(DATA, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
inst = '/Game/Wayfarer/Inspection472/C03Interior/Meshes/SM_C03_Interior'
rb = {'schema': 'c03-p17-rollback/1', 'replace': {'mesh': C.MESH, 'newFbx': 'fbx/SM_C03_Interior.fbx', 'sha256': FR['sha256'], 'expectedTriangles': FR['triangles'][1], 'slots': FR['slots'], 'identity': 'same mesh name, slots, pivot, units',
      'buildsOn': 'P16 Interior (%s); P16 isolation import pending, so import P17 to its own isolation path, e.g. /Game/Wayfarer/Inspection510/C03Cockpit/Meshes/SM_C03_Interior' % FR['sourceSha256'][:12]},
      'reuse': ['SM_C03_Cooling_A / B and the cold-chain pieces: P16 as delivered', 'SM_C03_Deck, textures, MIs, lights, collision, screens / widgets, camera: unchanged'],
      'levels': ['1: keep the installed Inspection472 Interior', '2: use the P16 Interior (cold chain only)', '3: re-import P16 or P8 FBX by SHA'], 'lod': 'none: net +%d on a 5,178-triangle cabin shell' % FR['netTriangles']}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump(jl(os.path.join(HERE, 'attempts-p17.json')), open(os.path.join(DATA, 'attempts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_Interior.fbx': os.path.join(W, 'fbx', 'SM_C03_Interior.fbx')}
for f in ('changed-parts.json', 'bindings.json', 'rollback.json', 'attempts.json'): files['data/' + f] = os.path.join(DATA, f)
files |= {'data/views.json': os.path.join(W, 'views.json'), 'reports/check-p17.json': os.path.join(W, 'check-p17.json'), 'reports/fbx-report.json': os.path.join(W, 'fbx-report.json'),
          'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p17_cockpit_detail.blend': os.path.join(W, 'blend', 'C03_p17_cockpit_detail.blend'),
          'backup/hull-nozzle-scope.json': os.path.join(W, 'hull-nozzle-scope.json')}
for vn in jl(os.path.join(W, 'views.json')):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P17_%s_%s.png' % (vn, st)); assert Image.open(p).size == (1280, 720); files['views/C03P17_%s_%s.png' % (vn, st)] = p
SRCF = ['p17_common.py', 'p17_geo.py', 'p17_fbx.py', 'p17_check.py', 'p17_render.py', 'p17_diff.py', 'p17_hull_scope.py', 'p17_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p17.json', 'README-p17.md']
files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p17-cockpit-detail', 'task': 'MAIN510 C-03 cockpit structure: console shell, three screen rear supports, seat base and back rebuilt in SM_C03_Interior (from P16); backup: phase-3 hull / twin-nozzle scope table (no mesh)',
       'contract': {'path': os.path.relpath(C.CONTRACT, C.GAME).replace('\\', '/'), 'sha256': C.CONTRACT_SHA}, 'source': C.CT['source'], 'dispatch': TOP, 'p16Package': {'sha256sums': '2e8360fb6e9de3986199321a60ad4acba11aebba57b0618eed0c457def4379e1', 'unchanged': True},
       'netTrianglesLOD0': FR['netTriangles'], 'totalWithP16': FR['netTriangles'] + C.CT['stage1NetAdded'], 'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempt': jl(os.path.join(HERE, 'attempts-p17.json'))['adopted'],
       'views': '2 pairs x 720p (approach, seated), Cycles CPU 4 threads, 96 samples', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p17.md')); print('P17_PACKAGE_OK', n, 'files SHA256SUMS', s)
