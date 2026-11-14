# ART-SHIP-C03 candidate-p18-hull-nozzles (Claude, MAIN511): data files (part map, materials / UV, nozzle coordinates, rollback) and the freeze.
# Usage: python p18_package.py <work dir>
import sys, os, json
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p18_common as C, w6_freeze as F
W = sys.argv[1]; PKG = os.path.join(C.SHIP, 'candidate-p18-hull-nozzles'); jl = C.jl
TOP = F.guard_top(C.LAB, ('## MAIN511',))      # read 2026-11-14 13:45: MAIN511 section, ART-SHIP-C03-hull-nozzles-main511.json and ART-SHIP-C03-coldchain-detail-main510-review.json
assert C.sha(C.CONTRACT) == C.CONTRACT_SHA
FR = jl(os.path.join(W, 'fbx-report.json')); CK = jl(os.path.join(W, 'check-p18.json')); assert CK['passed'] == CK['total'] and not CK['errors']
assert C.sha(os.path.join(W, 'fbx', C.MESH + '.fbx')) == FR['sha256']
DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True)
pcs = {p: dict(v, omissions='the old faces of this piece (flat exit discs, single tail / nose polygons, faceted drums)') for p, v in FR['pieces'].items() if not v.get('kept')}
cp = {'schema': 'c03-p18-part-map/1', 'units': 'UE cm', 'mesh': C.MESH, 'source': {'path': FR['source'], 'sha256': FR['sourceSha256']}, 'fbx': {'path': 'fbx/SM_C03_Hull.fbx', 'sha256': FR['sha256']}, 'triangles': FR['triangles'], 'net': FR['netTriangles'],
      'rebuiltPieces': pcs, 'editableButUnchanged': [p for p, v in FR['pieces'].items() if v.get('editableButUnchanged')], 'keptPieces': [p for p, v in FR['pieces'].items() if v.get('kept')], 'keptFacesValueEqual': FR['keptFacesValueEqual'],
      'loftNote': 'hull_shell_coat / dark / insulation unchanged in this batch: inside the 0.5 cm skin tolerance a subdivision cannot change the facet silhouette, and the corner normals are already partly smoothed (median 1 deg, max 11 deg from the face normals)'}
json.dump(cp, open(os.path.join(DATA, 'part-map.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
mt = {'schema': 'c03-p18-materials/1', 'slots': FR['slots'], 'instances': '/Game/Wayfarer/Inspection482/Wear/MI_C03_Exterior_mat_0000 / 0003 / 0004 / 0028 (installed, unchanged)', 'textures': {k: {'path': os.path.relpath(v, C.GAME).replace('\\', '/'), 'sha256': C.sha(v)} for k, v in C.TEX.items()},
      'uv0': 'each new face takes the exact affine UV map of its source face (front cap / drum side of the same sector / the single cap) applied to its corner projected onto that face: it samples the P7 / P7-r1 painting of the surface it replaces; max source fit residual %.1e texel' % FR['uvSourceAffineResidualTexel'],
      'uv1': 'source rule: dominant raw axis dropped, metres', 'slotPerPiece': {p: v['new']['slot'] for p, v in pcs.items()}, 'core': 'nozzle / aux core discs stay on mat_0003 as their own polygon groups (see part-map partFaces.core); no emission, no new slot'}
json.dump(mt, open(os.path.join(DATA, 'materials-uv.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
nz = {'schema': 'c03-p18-nozzles/1', 'units': 'UE cm, X forward', 'outlets': C.CT['outlets'], 'geometry': FR['data'], 'checks': CK['data'][[k for k in CK['data'] if k.startswith('O1')][0]], 'bounds': CK['data'][[k for k in CK['data'] if k.startswith('E1')][0]]}
json.dump(nz, open(os.path.join(DATA, 'nozzles-bounds.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p18-rollback/1', 'replace': {'mesh': C.MESH, 'newFbx': 'fbx/SM_C03_Hull.fbx', 'sha256': FR['sha256'], 'expectedTriangles': FR['triangles'][1], 'slots': FR['slots'], 'identity': 'same mesh name, slots, pivot, units; isolation path suggested /Game/Wayfarer/Inspection511/C03Hull/Meshes/SM_C03_Hull'},
      'lod1': {'proposal': 'installed P7 hull /Game/Wayfarer/Inspection482/Wear/Meshes/SM_C03_Hull (4,250 tris, same outline and slots)', 'screenSize': 'engineering sets it after the same-camera comparison (contract)'},
      'levels': ['1: keep the installed Inspection482 hull', '2: re-import the P7 hull FBX by SHA %s' % FR['sourceSha256']], 'unchanged': ['cargo doors, gear, stair, lift, glass, interior, collision, bindings, P10 plume mapping']}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump(jl(os.path.join(HERE, 'attempts-p18.json')), open(os.path.join(DATA, 'attempts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_Hull.fbx': os.path.join(W, 'fbx', 'SM_C03_Hull.fbx')}
for f in ('part-map.json', 'materials-uv.json', 'nozzles-bounds.json', 'rollback.json', 'attempts.json'): files['data/' + f] = os.path.join(DATA, f)
files |= {'data/views.json': os.path.join(W, 'views.json'), 'reports/check-p18.json': os.path.join(W, 'check-p18.json'), 'reports/fbx-report.json': os.path.join(W, 'fbx-report.json'), 'reports/render-report.json': os.path.join(W, 'render-report-final.json'),
          'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p18_hull_nozzles.blend': os.path.join(W, 'blend', 'C03_p18_hull_nozzles.blend'), 'backup/boarding-loading-scope.json': os.path.join(W, 'boarding-loading-scope.json')}
for vn in jl(os.path.join(W, 'views.json')):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P18_%s_%s.png' % (vn, st)); assert Image.open(p).size == (1280, 720); files['views/C03P18_%s_%s.png' % (vn, st)] = p
SRCF = ['p18_common.py', 'p18_geo.py', 'p18_fbx.py', 'p18_check.py', 'p18_render.py', 'p18_diff.py', 'p18_boarding_scope.py', 'p18_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p18.json', 'README-p18.md']
files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles', 'task': 'MAIN511 C-03 phase 3: twin nozzles (open bell, exit lip, throat, recessed core, drum grooves), mounting collars, aux exhaust, tail recesses and nose bevel rebuilt in SM_C03_Hull; backup: phase-4 boarding / loading boundary table (no mesh)',
       'contract': {'path': os.path.relpath(C.CONTRACT, C.GAME).replace('\\', '/'), 'sha256': C.CONTRACT_SHA}, 'source': C.CT['source'], 'dispatch': TOP, 'frozenUnchanged': C.FROZEN, 'netTrianglesLOD0': FR['netTriangles'], 'totalWithP16P17': FR['netTriangles'] + C.CT['priorCandidateNet'],
       'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempt': jl(os.path.join(HERE, 'attempts-p18.json'))['adopted'], 'views': '2 pairs x 720p (contract exterior-front / exterior-rear), Cycles CPU 4 threads, 64 samples', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p18.md')); print('P18_PACKAGE_OK', n, 'files SHA256SUMS', s)
