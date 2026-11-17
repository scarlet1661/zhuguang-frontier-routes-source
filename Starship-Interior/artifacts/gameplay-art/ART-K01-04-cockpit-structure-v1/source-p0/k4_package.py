# ART-K01-04 (Claude, MAIN604): collects the work outputs into the three delivery folders (built as *.building, renamed by hand after the
# README files are written). Plain Python. Nothing outside ART-K01-04-cockpit-structure-v1 is written.
#   source-p0                  the generator and check scripts, with byte copies of the two helper modules they import
#   candidate-liner-p0         main item: 12 FBX, editable .blend, data, four grey previews
#   stopped-return-p0          backup item: stopped after two attempts; evidence only, no candidate FBX
# Usage: python k4_package.py <game root> <work dir> <stage: collect|sums>
import os, sys, json, shutil, hashlib, datetime
GAME, WORK, STAGE = sys.argv[1:4]; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); ROOT = os.path.join(GA, 'ART-K01-04-cockpit-structure-v1')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def J(p): return json.load(open(p, encoding='utf-8'))
def rel(p): return os.path.relpath(p, GAME).replace('\\', '/')
SRC, CAND, STOP = (os.path.join(ROOT, n + '.building') for n in ('source-p0', 'candidate-liner-p0', 'stopped-return-p0'))
def sums(d):
    fs = sorted(os.path.relpath(os.path.join(r, f), d).replace('\\', '/') for r, _, ff in os.walk(d) for f in ff if f != 'SHA256SUMS.txt'); assert not any('__pycache__' in f for f in fs), d
    open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(d, *f.split('/'))), f) for f in fs)); return len(fs), sha(os.path.join(d, 'SHA256SUMS.txt'))
if STAGE == 'sums':
    for d in (SRC, CAND, STOP): print(os.path.basename(d), sums(d))
    sys.exit(0)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-04-cockpit-structure-main604.json'); CON = J(CONP); SP = {p['id']: p for p in CON['sourceParts']}
for d in (SRC, CAND, STOP): assert not os.path.exists(d) and not os.path.exists(d[:-9]), d
for d in (SRC, os.path.join(CAND, 'fbx'), os.path.join(CAND, 'blend'), os.path.join(CAND, 'data'), os.path.join(CAND, 'previews'), os.path.join(STOP, 'data'), os.path.join(STOP, 'previews')): os.makedirs(d)
# ---- source
for f in ('k4_geom.py', 'k4_parts.py', 'k4_export.py', 'k4_verify.py', 'k4_extract.py', 'k4_view.py', 'k4_clear.py', 'k4_sight.py', 'k4_return_contacts.py', 'k4_return_seat.py', 'k4_package.py'): shutil.copy2(os.path.join(WORK, f), os.path.join(SRC, f))
helpers = {'fbx_raw.py': os.path.join(GA, 'ART-FUT-DETAIL-02-cockpit-equipment-v1', 'staging-p3', 'source', 'fbx_raw.py'), 'd03_geom.py': os.path.join(GA, 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p3', 'source', 'd03_geom.py')}
for f, p in helpers.items(): shutil.copy2(p, os.path.join(SRC, f)); assert sha(os.path.join(SRC, f)) == sha(p)
fr = next(i for i in CON['inputs'] if i['path'].endswith('fbx_raw.py')); assert sha(helpers['fbx_raw.py']) == fr['sha256'], 'fbx_raw differs from the contract input'
# ---- main candidate
for f in sorted(os.listdir(os.path.join(WORK, 'exp_main', 'fbx'))): shutil.copy2(os.path.join(WORK, 'exp_main', 'fbx', f), os.path.join(CAND, 'fbx', f))
shutil.copy2(os.path.join(WORK, 'exp_main', 'blend', 'K0104_LeftLiner.blend'), os.path.join(CAND, 'blend', 'K0104_LeftLiner.blend'))
for a, b in (('before_left.png', 'before_left.png'), ('a1_left.png', 'after_left.png'), ('before_centre.png', 'before_centre.png'), ('a1_centre.png', 'after_centre.png')): shutil.copy2(os.path.join(WORK, 'out', a), os.path.join(CAND, 'previews', b))
parts = J(os.path.join(WORK, 'cand', 'parts.json')); ver = J(os.path.join(WORK, 'verify_main.json')); assert ver['pass'] and not ver['failures']
json.dump(parts['main'], open(os.path.join(CAND, 'data', 'build-report.json'), 'w', encoding='utf-8'), indent=1); shutil.copy2(os.path.join(WORK, 'verify_main.json'), os.path.join(CAND, 'data', 'verify.json'))
shutil.copy2(os.path.join(WORK, 'clear_a1.json'), os.path.join(CAND, 'data', 'neighbour-clearance.json')); sight = J(os.path.join(WORK, 'sight_main.json')); assert sight['pass']; shutil.copy2(os.path.join(WORK, 'sight_main.json'), os.path.join(CAND, 'data', 'sightline-and-picture-change.json'))
import numpy as np
z = np.load(os.path.join(WORK, 'ctx.npz')); meta = json.loads(str(z['meta']))
json.dump({'what': 'cockpit context of the grey comparison scene (k4_extract.py): every opaque visual manifest part reaching into X 430..1010, Y -345..345, Z -25..320; transparent parts left out', 'parts': len(meta), 'triangles': sum(m['tris'] for m in meta),
           'installedCandidatesUsed': {w: sorted(m['id'] for m in meta if m['from'] == w) for w in sorted(set(m['from'] for m in meta)) if w != 'source'},
           'note': 'the MAIN603 console shell r3 is not in this scene (source ConsoleBridge shown); it is not a neighbour of any edited face',
           'camera': {'eyeUeCm': [725, 0, 187], 'leftTargetUeCm': [810, -128, 112], 'centreTargetUeCm': [846, 0, 94], 'horizontalFovDeg': 76, 'size': [1280, 720]},
           'material': 'one uniform grey (base 0.42, roughness 0.62) on every part; back faces see-through like the one-sided game materials, two-sided source materials kept two-sided',
           'lights': 'identical for before and after: ceiling area 9 W, pilot-side fill 4 W, one sun (strength 1.6) along the direction of the MAIN205 high-bay lamp; Cycles CPU 64 samples, OIDN, Standard view transform, exposure 0'},
          open(os.path.join(CAND, 'data', 'comparison-scene.json'), 'w', encoding='utf-8'), indent=1)
rows = []
for pid in CON['main']['ids']:
    s = SP[pid]; nat = s['native']['path']; lods = []
    for l in range(3):
        f = os.path.join(CAND, 'fbx', '%s_LOD%d.fbx' % (pid, l)); v = ver['files']['fbx/%s_LOD%d.fbx' % (pid, l)]
        lods.append({'lod': l, 'fbx': 'fbx/%s_LOD%d.fbx' % (pid, l), 'sha256': sha(f), 'node': pid, 'slot': v['materials'][0], 'triangles': v['triangles'], 'keptSourceTriangles': v['kept']['triangles'], 'addedTriangles': v['triangles'] - v['kept']['triangles'], 'lcl': v['lcl']})
    rows.append({'id': pid, 'sourceId': s['sourceId'], 'name': s['name'], 'sourcePath': s['sourcePath'],
                 'source': {'fbx': rel(s['source']['path']), 'sha256': sha(s['source']['path']), 'sameAsContract': sha(s['source']['path']) == s['source']['sha256'], 'node': pid, 'triangles': s['triangles'], 'slots': s['slots'], 'originUeCm': s['origin'], 'boundsMinUeCm': s['boundsMin'], 'boundsMaxUeCm': s['boundsMax']},
                 'current': {'nativeAsset': s['nativeAsset'], 'nativeFile': rel(nat), 'nativeFileSha256': sha(nat), 'sameAsContract': sha(nat) == s['native']['sha256'], 'materials': s['materials'], 'runtimeBinding': s['runtimeBinding']},
                 'candidate': {'lods': lods, 'placement': 'unchanged: pivot at the ship origin like the source part; world UE cm = file vertex x (100, -100, 100); Lcl transform equal to the source batch model', 'slot': 'slot 0 keeps the source slot name %s and the installed material %s; no new material, instance or texture' % (s['slots'][0], s['materials'][0]),
                               'sourceTriangles': 'all %d kept corner for corner (position, normal, UVMap, SourceProjection); the added solids follow them in the triangle list' % s['triangles'], 'collision': 'none before and after (runtime-bindings: collisionEnabled false); no UCX in the FBX',
                               'editableDomain': CON['main']['editableDomains'][pid], 'features': parts['main']['features'][pid]},
                 'rollback': {'mesh': s['nativeAsset'], 'overrideMaterials': 0, 'note': 'a private import leaves the source native file untouched; rollback is the original mesh path'}})
assert all(r['source']['sameAsContract'] and r['current']['sameAsContract'] for r in rows)
json.dump({'schema': 'main604-replacement-map/1', 'task': 'MAIN604', 'item': 'main: left cockpit liner sample', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
           'coordinates': 'UE cm, ship origin', 'triangles': {'candidate': ver['totals'], 'budget': ver['budget'], 'source': parts['main']['sourceTotal']}, 'newTextures': 0, 'newMaterialInstances': 0, 'newMaterialSlots': 0, 'parts': rows},
          open(os.path.join(CAND, 'data', 'replacement-map.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
json.dump({'request': 'ART-K01-04 left cockpit liner sample, grey-model first (MAIN604 main item)', 'author': 'Claude', 'date': datetime.date.today().isoformat(), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'attempt': '1 of 2 (delivered)', 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
           'status': 'grey same-view comparison shows a clear gain; staged for engineering; nothing written into Unreal, Unity, frozen packages or saves', 'triangles': {'byLod': ver['totals'], 'budget': ver['budget'], 'source': parts['main']['sourceTotal']},
           'files': {'fbx': sorted(os.listdir(os.path.join(CAND, 'fbx'))), 'blend': 'blend/K0104_LeftLiner.blend', 'previews': sorted(os.listdir(os.path.join(CAND, 'previews'))), 'data': sorted(os.listdir(os.path.join(CAND, 'data')))},
           'checks': {'verifyPass': ver['pass'], 'sightlinePass': sight['pass'], 'leftViewPixelsShowingAddedGeometry': sight['views']['left']['pixelsShowingAddedGeometry'], 'centreViewPixelsShowingAddedGeometry': sight['views']['centre']['pixelsShowingAddedGeometry']},
           'previewNote': 'Blender Cycles CPU grey pictures for judging form; not Unreal or GPU results'}, open(os.path.join(CAND, 'manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
# ---- stopped backup: evidence only
for a, b in (('before_left.png', 'before_left.png'), ('r1_left.png', 'attempt1_left.png'), ('r2_left.png', 'attempt2_left.png'), ('r2_crop.png', 'crop_before_attempt1_attempt2_x2.png')): shutil.copy2(os.path.join(WORK, 'out', a), os.path.join(STOP, 'previews', b))
for a, b in (('sight_return_a1.json', 'attempt1-picture-change.json'), ('sight_return.json', 'attempt2-picture-change.json'), ('return_contacts.json', 'side-face-neighbours.json'), ('return_seat.json', 'attempt2-contact-under-the-openings.json'), ('verify_return.json', 'attempt2-fbx-read-back.json')): shutil.copy2(os.path.join(WORK, a), os.path.join(STOP, 'data', b))
json.dump({'attempts': parts['backup'], 'attemptParameters': {'1': {'plateBand': 4.5, 'baseBand': 3.0, 'posts': 3.2, 'insetDepth': 2.5, 'bevel': 1.0}, '2': {'plateBand': 5.0, 'baseBand': 3.5, 'posts': 3.5, 'insetDepth': 4.0, 'bevel': 2.0}}, 'note': 'parts.json of the last build (attempt 2); no FBX is delivered for the backup'}, open(os.path.join(STOP, 'data', 'build-report.json'), 'w', encoding='utf-8'), indent=1)
print('collected', {os.path.basename(d): sum(len(ff) for _, _, ff in os.walk(d)) for d in (SRC, CAND, STOP)})
print('map', json.dumps([(r['id'], [(l['triangles'], l['sha256'][:8]) for l in r['candidate']['lods']]) for r in rows]))
