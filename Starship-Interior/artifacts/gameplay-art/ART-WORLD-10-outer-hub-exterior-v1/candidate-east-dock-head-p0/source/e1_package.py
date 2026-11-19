# MAIN650 packaging: re-check ArtRequests, verify the FBX, build candidate-east-dock-head-p0.building, SHA256SUMS, rename, handoff.
# Usage: python e1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
assert '给 Claude：北辰东侧大型船站端接驳头' in open(AR, encoding='utf-8').read()
L = jl(os.path.join(HERE, 'hd', 'layout.json')); FB = os.path.join(HERE, 'out', 'fbx', 'SM_W10_EastDockHead_Grey.fbx'); d = K.read(FB); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]
PV = K.value(g.one('PolygonVertexIndex').props[0]); assert int((PV < 0).sum()) == L['triangles'] == 324
ROOT = os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1'); DST = os.path.join(ROOT, 'candidate-east-dock-head-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
cp('out/fbx/SM_W10_EastDockHead_Grey.fbx', 'fbx/SM_W10_EastDockHead_Grey.fbx'); cp('out/blend/EastDockHead_Grey.blend', 'blend/EastDockHead_Grey.blend')
for a, b in (('hd/layout.json', 'data/layout.json'), ('bk/corridor-backup.json', 'data/corridor-backup.json'), ('scn/scene.json', 'data/scene.json'), ('out/rnd/render-report.json', 'data/render-report.json'), ('out/sheets/frame-metrics.json', 'data/frame-metrics.json'),
             ('out/sheets/pair_deck_720.png', 'views/pair_deck_720.png'), ('out/sheets/pair_berth-back_720.png', 'views/pair_berth-back_720.png'), ('out/sheets/east-dock-plan.png', 'views/east-dock-plan.png'), ('README.md', 'README.md')): cp(a, b)
for v in ('deck', 'berth-back', 'approach-east', 'arrival', 'overview'):
    for s in ('before', 'after'): cp('out/rnd/DH_%s_%s.png' % (v, s), 'views/DH_%s_%s.png' % (v, s))
for f in ('a1_scene.py', 'a2_head.py', 'b1_export_render_bl.py', 'b0_walk_ref.py', 'c1_backup.py', 'd1_sheets.py', 'e1_package.py'): cp(f, 'source/' + f)
T = L['transform']; ROW = {'id': 'outer_hub/east_dock_head_grey (proposal, not installed)', 'site': 'outer_hub', 'locationUeCm': T['locationUeCm'], 'xAxisUe': T['xAxisUe'], 'yAxisUe': T['yAxisUe'], 'zAxisUe': T['zAxisUe'], 'scale': T['scale'],
       'asset': 'fbx/SM_W10_EastDockHead_Grey.fbx', 'pivot': 'deck edge point (113, 133, -2.05) m', 'fbxConvention': 'WORLD-04 pieces (author frame (UE.y, UE.x, z) cm about the pivot, -Y forward / Z up, UnitScaleFactor 1)', 'collision': 'none (appearance greybox, operations closed)', 'slots': L['slots'], 'parameters': L['parameters']}
json.dump(ROW, open(os.path.join(BLD, 'data', 'assembly-transform.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); FM = jl(os.path.join(HERE, 'out', 'sheets', 'frame-metrics.json')); BKJ = jl(os.path.join(HERE, 'bk', 'corridor-backup.json'))
H = {'schema': 'main650-handoff/1', 'task': 'MAIN650 北辰 east off-station dock: station-side docking head greybox (single isolated version, operations closed)', 'author': 'Claude', 'date': '2026-11-18',
     'basis': "user's instruction of 2026-11-18 and ArtRequests MAIN650 (read last at file time %s); no contract file" % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W10_EastDockHead_Grey.fbx', 'sha256': sha(FB), 'triangles': 324}, 'transform': ROW},
     'skew': {'axisFromEastDeg': L['sizesM']['shipCollar']['axisFromEastDeg'], 'skewAdaptorM': L['sizesM']['shipCollar']['skewAdaptorM'], 'collar': 'square to the ship side x 120 (normal -x)', 'shipDoor': 'height / sill are parameters'},
     'visibility': FM, 'readability': 'recognisable only from the deck (about 17 m): door, tube, supports and the ship-side collar; from 217 m (berth look-back) and farther it is a ~70 x 30 px patch behind a lamp post and the yard column; hidden in the Outer564 arrival view',
     'backup': {k: BKJ[k] for k in ('widestPathLengthM', 'firstConflict', 'longestStraightM', 'longestStraightFromTo', 'footprintAreaM2')},
     'forEngineering': {'E650-01': 'isolated import of the FBX at (11300, 13300, -205) cm under the outer_hub root, no rotation, no collision', 'E650-02': 'same-camera capture of the berth look-back (Hub645 berth-orbit-toward-hall) and a deck walk view near the head', 'E650-03': 'ship door height / sill: re-run source/a2_head.py with the ship-type values', 'E650-04': 'the corridor footprint (131.7 m) is only drawn; laying it and opening the 005 wall stay engineering decisions'},
     'notDone': ['no engine import / capture', 'tank647 supports absent from the CPU scene (no readable source)', 'no corridor laid, no wall cut']}
HP = os.path.join(ROOT, 'handoff-main650-east-dock-head.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
