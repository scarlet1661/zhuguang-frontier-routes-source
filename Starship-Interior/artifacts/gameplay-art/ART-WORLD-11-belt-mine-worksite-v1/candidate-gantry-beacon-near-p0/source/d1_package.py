# MAIN666 packaging: re-check ArtRequests, verify the FBX, build candidate-gantry-beacon-near-p0.building, binding, SHA256SUMS, rename, handoff.  Usage: python d1_package.py <ArtRequests mtime>
import os, sys, json, shutil, hashlib, datetime, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); mt = lambda: datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S')
assert mt() == sys.argv[1], ('ArtRequests changed', mt()); assert '## MAIN666 · 砾环门架近景示位灯灯头（给 Claude）' in open(AR, encoding='utf-8').read()
BR, CK, FM = jl(os.path.join(HERE, 'bd', 'build-report.json')), jl(os.path.join(HERE, 'out', 'check-report.json')), jl(os.path.join(HERE, 'out', 'frame-metrics.json')); assert CK['allPassed']
FB = os.path.join(HERE, 'bd', 'fbx', 'SM_W11_GantryBeaconNear_C0.fbx'); assert sha(FB) == BR['candidate']['sha256']
ROOT = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); DST = os.path.join(ROOT, 'candidate-gantry-beacon-near-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
for a, b in (('bd/fbx/SM_W11_GantryBeaconNear_C0.fbx', 'fbx/SM_W11_GantryBeaconNear_C0.fbx'), ('bd/build-report.json', 'data/build-report.json'), ('out/check-report.json', 'data/check-report.json'), ('out/frame-metrics.json', 'data/frame-metrics.json'),
             ('rnd/render-record.json', 'data/render-record.json'), ('out/pair_mouth_720.png', 'views/pair_mouth_720.png'), ('out/crop4x_mouth.png', 'views/crop4x_mouth.png'), ('rnd/beacon_mouth_before_720.png', 'views/beacon_mouth_before_720.png'),
             ('rnd/beacon_mouth_after_720.png', 'views/beacon_mouth_after_720.png'), ('README.md', 'README.md'), ('a1_build.py', 'source/a1_build.py'), ('b1_frames_bl.py', 'source/b1_frames_bl.py'), ('c1_check_sheets.py', 'source/c1_check_sheets.py'), ('d1_package.py', 'source/d1_package.py')): cp(a, b)
BIND = {'task': 'MAIN666 belt-mine gantry beacon near head', 'rows': {'belt_mine/reuse04': {'locationUeCm': [-4300.0, 7500.0, 4300.0]}, 'belt_mine/reuse05': {'locationUeCm': [4300.0, 7500.0, 4300.0]}},
        'axes': 'identity (xAxisUe 1,0,0 / yAxisUe 0,1,0 / zAxisUe 0,0,1), scale 1 - the rows unchanged', 'nearVisual': {'fbx': 'fbx/SM_W11_GantryBeaconNear_C0.fbx', 'sha256': sha(FB), 'lods': 1, 'triangles': CK['triangles'][1], 'pivotAndLclRotation': 'as the installed C0 LOD2 FBX (same file frame, Lcl Rotation (0, 0, 180), UnitScaleFactor 1)'},
        'slots': [{'index': 0, 'name': 'MI_AGP006_StructureDark', 'use': 'installed frame instance', 'triangles': BR['triangles']['bySlot']['MI_AGP006_StructureDark']}, {'index': 1, 'name': 'MI_AGP006_Beacon', 'use': 'installed emissive beacon instance', 'triangles': BR['triangles']['bySlot']['MI_AGP006_Beacon']}],
        'switch': FM['switch'], 'far': 'installed /Game/World428/Reuse/SM_W02_Relay_MastBeacons_C0 with forcedLod 3 beyond the switch distance (734 m and 2.04 km keep it)', 'unchanged': ['shared C0 asset', 'collision / query asset', 'lamp position', 'brightness'],
        'rollback': 'drop the private near visual from both rows: they render the installed C0 again'}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
assert mt() == sys.argv[1], 'ArtRequests changed during packaging'
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt'))
H = {'schema': 'main666-handoff/1', 'task': 'MAIN666 belt-mine gantry beacon: private near-range head for reuse04 / reuse05 (one attempt)', 'author': 'Claude', 'date': '2026-11-19',
     'basis': "ArtRequests MAIN666 (read last at file time %s) and the user's instruction of 2026-11-19; no contract file" % sys.argv[1], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': BIND['nearVisual'], 'binding': 'data/binding.json'},
     'verdict': 'readable at the native 180 m cockpit frame (CPU): on reuse05 the centre column shows ~14 px orange cover, a 2 px dark rim, a 3 px lit glass band and the dark seat; reuse04 (231 m) ~1.4 px rim, marginal',
     'cost': {'orangePxAt180m': {k: v['orangePx'] for k, v in FM['lamps'].items()}, 'note': 'near orange area -44 % on reuse05; far views keep the installed head'}, 'switch': FM['switch'],
     'forEngineering': {'E666-01': 'isolated import of the near FBX on both rows with the installed StructureDark / Beacon instances', 'E666-02': 'near / far switch at about 300 m (installed C0 forcedLod 3 beyond)', 'E666-03': 'ordinary-client capture at the 180 m Snow Owl cockpit view and a check that 734 m / 2.04 km are unchanged'},
     'notDone': ['no engine import / capture', 'no collision, light position or brightness change', 'shared C0 asset untouched']}
HP = os.path.join(ROOT, 'handoff-main666-gantry-beacon-near.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
