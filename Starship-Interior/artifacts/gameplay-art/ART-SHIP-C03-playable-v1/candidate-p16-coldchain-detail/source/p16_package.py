# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): step 6 - data files (changed parts, bindings, rollback / reuse, LOD) and the freeze.
# Usage: python p16_package.py <work dir>
import sys, os, json, hashlib, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p16_common as C, w6_freeze as F
W = sys.argv[1]; SHIP = C.SHIP; PKG = os.path.join(SHIP, 'candidate-p16-coldchain-detail'); sha = C.sha; jl = C.jl
TOP = F.guard_top(C.LAB, ('## MAIN509',))      # read 2026-11-14 00:09: MAIN509 section, contract ART-SHIP-C03-coldchain-detail-main509.json, Detail509 baseline
assert C.sha(C.CONTRACT) == C.CONTRACT_SHA
FR = jl(os.path.join(W, 'fbx-report.json')); CK = jl(os.path.join(W, 'check-p16.json')); assert CK['passed'] == CK['total'] and not CK['errors']
RR = jl(os.path.join(W, 'render-report-final.json')); VD = jl(os.path.join(W, 'visual-diff.json')); CP = jl(os.path.join(W, 'cockpit', 'cockpit-proposal.json'))
for m, r in FR['meshes'].items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == r['sha256'], m
DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True); INV = C.BL['meshInventory']
inst = {i['id']: i for i in C.CT['installedSources']}; P8B = jl(os.path.join(C.P8, 'data', 'bindings.json'))
# ---------------------------------------------------------------- changed parts: old piece -> new face range, parts, explicit additions / omissions
cp = {'schema': 'c03-p16-changed-parts/1', 'units': 'UE cm', 'faceIndexing': 'polygon order in the FBX; triangles = polygon corners - 2', 'meshes': {}}
for m, r in FR['meshes'].items():
    pcs = {}
    for p, v in r['pieces'].items():
        if v.get('kept'): continue
        pcs[p] = {'old': v['old'], 'new': v['new'], 'slot': v['slot'], 'roles': v['roles'], 'parts': v['parts'],
                  'additions': [k for k in v['parts'] if k != 'shell'], 'omissions': 'the old box faces of this piece; contact faces hidden between this piece and its neighbours in the same cabinet / bay are not rebuilt (one union shell)'}
    cp['meshes'][m] = {'source': {'path': r['source'], 'sha256': r['sourceSha256']}, 'fbx': {'path': 'fbx/%s.fbx' % m, 'sha256': r['sha256']}, 'triangles': r['triangles'], 'net': r['netTriangles'],
                       'keptPieces': [p for p, v in r['pieces'].items() if v.get('kept')], 'keptFacesValueEqual': r['keptFacesValueEqual'], 'changedPieces': pcs}
cp['netTriangles'] = FR['netTriangles']; json.dump(cp, open(os.path.join(DATA, 'changed-parts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- bindings: same slots, same installed P8 instances and textures; swatches used
bd = {'schema': 'c03-p16-bindings/1', 'rule': 'no new slot, no new material instance, no new texture: the three meshes keep the P8 slot names / order and the installed P8 instances; the new faces sample flat swatches of the frozen P8 atlas at one density',
      'textures': P8B['textures'], 'instances': {k: {'path': '/Game/Wayfarer/Inspection472/C03Interior/Materials/' + k, 'unchanged': True} for k in P8B['instances']},
      'meshes': {m: {'fbx': 'fbx/%s.fbx' % m, 'sha256': FR['meshes'][m]['sha256'], 'slots': P8B['meshes'][m]['slots']} for m in FR['meshes']},
      'swatches': FR['swatches'], 'densityTexelPerCm': C.DENSITY, 'roles': {'equip': 'cabinet paint', 'bay': 'cooling service panels, bay shells', 'baypanel': 'bay service panels', 'metal': 'edges, rebates, blades, manifolds, deck glands, bolts', 'pad': 'toe recesses, seams, gasket grooves, grille backs, tie-down tracks', 'deck': 'insulated lines, bay floor'},
      'importSettings': P8B['importSettings'] | {'note': 'same as P8: Import Normals, MikkTSpace tangents from UV0, do not create materials, keep slot names; UV1 follows the source projection'}}
json.dump(bd, open(os.path.join(DATA, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- rollback / reuse map and LOD
rb = {'schema': 'c03-p16-rollback/1', 'replace': [], 'reuse': [], 'rollback': []}
for m in FR['meshes']:
    rb['replace'].append({'mesh': m, 'newFbx': 'fbx/%s.fbx' % m, 'sha256': FR['meshes'][m]['sha256'], 'expectedTriangles': FR['meshes'][m]['triangles'][1], 'slots': FR['meshes'][m]['slots'],
                          'installed': inst[m], 'suggestedIsolationPath': '/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/' + m, 'identity': 'same mesh name, same slot names / order, same pivot (ship origin), same units'})
    rb['rollback'].append({'mesh': m, 'to': 'installed P8 asset ' + inst[m]['unrealPath'] + ' (unchanged on disk) or re-import ' + FR['meshes'][m]['source'], 'sha256': FR['meshes'][m]['sourceSha256']})
rb['reuse'] = [{'what': 'SM_C03_Deck', 'how': 'unchanged installed asset ' + inst['SM_C03_Deck']['unrealPath']}, {'what': 'T_C03_Interior_BC / N / ORM + MI_C03_Interior_mat_0028 / 0004 / 0000 / 0003, shared MI_mat_0003', 'how': 'unchanged installed P8 assets'},
               {'what': 'lights, fixtures, collision boxes, mechanisms, markers, robot stands / contacts, screens', 'how': 'unchanged (Content/Vessels/C03/bindings.json ' + C.BL['runtimeBinding']['sha256'][:12] + '...)'}]
rb['levels'] = ['1: keep the installed Inspection472 meshes (nothing replaced)', '2: per mesh: point the C03 binding back to the Inspection472 asset', '3: re-import the P8 FBX by SHA']
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
lod = {'schema': 'c03-p16-lod/1', 'rule': 'contract: LOD1/2 only for substantially increased meshes; current installed geometry as distant fallback',
       'SM_C03_Cooling_A': {'LOD0': 'fbx/SM_C03_Cooling_A.fbx (%d tris)' % FR['meshes']['SM_C03_Cooling_A']['triangles'][1], 'LOD1': {'reuse': inst['SM_C03_Cooling_A']['unrealPath'], 'sourceFbx': FR['meshes']['SM_C03_Cooling_A']['source'], 'tris': 24, 'suggestedScreenSize': 0.12, 'why': 'same outer box (the new faces are all inside it), same slots'}},
       'SM_C03_Cooling_B': {'LOD0': 'fbx/SM_C03_Cooling_B.fbx (%d tris)' % FR['meshes']['SM_C03_Cooling_B']['triangles'][1], 'LOD1': {'reuse': inst['SM_C03_Cooling_B']['unrealPath'], 'sourceFbx': FR['meshes']['SM_C03_Cooling_B']['source'], 'tris': 24, 'suggestedScreenSize': 0.12, 'why': 'same outer box, same slots'}},
       'SM_C03_Interior': {'LOD0': 'fbx/SM_C03_Interior.fbx (%d tris, +%d)' % (FR['meshes']['SM_C03_Interior']['triangles'][1], FR['meshes']['SM_C03_Interior']['netTriangles']), 'LOD1': 'none proposed: the whole cabin shell is one mesh seen from inside; +49 % is in the four bays only, and an LOD switch would swap the liner and screens too'}}
json.dump(lod, open(os.path.join(DATA, 'lod.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
att = jl(os.path.join(HERE, 'attempts-p16.json')); json.dump(att, open(os.path.join(DATA, 'attempts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- freeze
files = {'fbx/%s.fbx' % m: os.path.join(W, 'fbx', m + '.fbx') for m in FR['meshes']}
for f in ('changed-parts.json', 'bindings.json', 'rollback.json', 'lod.json', 'attempts.json'): files['data/' + f] = os.path.join(DATA, f)
files |= {'data/views.json': os.path.join(W, 'views.json'), 'reports/check-p16.json': os.path.join(W, 'check-p16.json'), 'reports/fbx-report.json': os.path.join(W, 'fbx-report.json'),
          'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'),
          'blend/C03_p16_coldchain_detail.blend': os.path.join(W, 'blend', 'C03_p16_coldchain_detail.blend'),
          'cockpit/C03P16_cockpit_section.png': os.path.join(W, 'cockpit', 'C03P16_cockpit_section.png'), 'cockpit/C03P16_cockpit_plan.png': os.path.join(W, 'cockpit', 'C03P16_cockpit_plan.png'), 'cockpit/cockpit-proposal.json': os.path.join(W, 'cockpit', 'cockpit-proposal.json')}
for vn in jl(os.path.join(W, 'views.json')):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P16_%s_%s.png' % (vn, st)); assert Image.open(p).size == (1280, 720); files['views/C03P16_%s_%s.png' % (vn, st)] = p
SRCF = ['p16_common.py', 'p16_geo.py', 'p16_fbx.py', 'p16_check.py', 'p16_render.py', 'p16_diff.py', 'p16_cockpit.py', 'p16_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p16.json', 'README-p16.md']
files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p16-coldchain-detail', 'task': 'MAIN509 C-03 cold-chain working area, first refinement batch: Cooling_A / B and the 24 cold_ pieces of SM_C03_Interior rebuilt inside their old solids; backup: driving-station structure proposal (no mesh)',
       'contract': {'path': os.path.relpath(C.CONTRACT, C.GAME).replace('\\', '/'), 'sha256': C.CONTRACT_SHA}, 'baseline': C.CT['baseline'], 'dispatch': TOP, 'sources': C.CT['sourceMeshes'],
       'p8Package': {'sha256sums': 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b', 'unchanged': True}, 'netTrianglesLOD0': FR['netTriangles'], 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'attempt': att['adopted'], 'views': '2 pairs x 720p, Cycles CPU 4 threads, 96 samples', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p16.md')); print('P16_PACKAGE_OK', n, 'files SHA256SUMS', s)
