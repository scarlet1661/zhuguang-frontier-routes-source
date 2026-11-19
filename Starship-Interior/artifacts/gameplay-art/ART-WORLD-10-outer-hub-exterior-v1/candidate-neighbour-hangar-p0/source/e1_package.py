# 北辰 neighbour hangar packaging: re-check ArtRequests, verify the FBX reads back, build candidate-neighbour-hangar-p0.building, SHA256SUMS, rename, handoff.
# Usage: python e1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
assert '## MAIN644 · 北辰邻库尺度与站外对接预留' in open(AR, encoding='utf-8').read()
FB = os.path.join(HERE, 'out', 'fbx', 'SM_W10_NeighbourHangar_Grey.fbx'); d = K.read(FB); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]
PV = K.value(g.one('PolygonVertexIndex').props[0]); mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']; L = jl(os.path.join(HERE, 'hg', 'layout.json'))
assert int((PV < 0).sum()) == L['triangles'] == 420 and mats == L['slots'], (int((PV < 0).sum()), mats)
ROOT = os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1'); DST = os.path.join(ROOT, 'candidate-neighbour-hangar-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
cp('out/fbx/SM_W10_NeighbourHangar_Grey.fbx', 'fbx/SM_W10_NeighbourHangar_Grey.fbx'); cp('out/blend/NeighbourHangar_Grey.blend', 'blend/NeighbourHangar_Grey.blend')
for a, b in (('hg/layout.json', 'data/layout.json'), ('dr/ship-fit.json', 'data/ship-fit.json'), ('scn/scene.json', 'data/scene.json'), ('rnd/render-report.json', 'data/render-report.json'), ('pairs/frame-metrics.json', 'data/frame-metrics.json')): cp(a, b)
for v in ('arrival', 'berth-back', 'overview'):
    cp('pairs/pair_%s_720.png' % v, 'views/pair_%s_720.png' % v)
    for s in ('before', 'after'): cp('rnd/NH_%s_%s.png' % (v, s), 'views/NH_%s_%s.png' % (v, s))
cp('dr/neighbour-hangar-sections.png', 'views/neighbour-hangar-sections.png'); cp('dr/beichen-master-plan.png', 'views/beichen-master-plan.png')
for f in ('a1_scene.py', 'a2_hangar.py', 'b1_blend_bl.py', 'b2_render_bl.py', 'c1_drawings.py', 'd1_pairs.py', 'e1_package.py'): cp(f, 'source/' + f)
cp('README.md', 'README.md')
T = L['transform']; ROW = {'id': 'outer_hub/neighbour_hangar_grey (proposal, not installed)', 'site': 'outer_hub', 'locationUeCm': T['locationUeCm'], 'xAxisUe': T['xAxisUe'], 'yAxisUe': T['yAxisUe'], 'zAxisUe': T['zAxisUe'], 'scale': T['scale'],
       'asset': 'fbx/SM_W10_NeighbourHangar_Grey.fbx (engineering picks the content path)', 'fbxConvention': 'WORLD-04 pieces: author frame (UE.y, UE.x, z) cm about the pivot, -Y forward / Z up, UnitScaleFactor 1 (as w04_export.py)', 'pivot': 'opening floor centre, site (-149, 60, -2.05) m',
       'collision': 'none proposed (appearance greybox, operations closed)', 'slots': L['slots'], 'notTouched': ['assembly.json', 'collision', 'parking logic', 'saves', 'frozen packages']}
json.dump(ROW, open(os.path.join(BLD, 'data', 'assembly-transform.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); FIT = jl(os.path.join(HERE, 'dr', 'ship-fit.json'))
H = {'schema': 'main644-handoff/1', 'task': 'MAIN644 北辰 neighbour hangar greybox (appearance only, operations closed) + ship fit + off-station dock reservation', 'author': 'Claude', 'date': '2026-11-18',
     'basis': "user's direct instructions of 2026-11-18 and ArtRequests MAIN644 (read last at file time %s); no contract file" % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W10_NeighbourHangar_Grey.fbx', 'sha256': sha(FB), 'triangles': 420}, 'blend': 'blend/NeighbourHangar_Grey.blend', 'transform': ROW},
     'conclusion': 'the normal arrival camera (Outer564 arrival, 260 m out) shows best that 北辰 has another berth: the player berth in the centre, the neighbour hangar front-right with its opening, ribbed side wall and apron',
     'readability720': {'arrival': 'player berth and hangar both recognisable; opening + side wall read the 37 m depth; apron stripe shows where ships enter', 'berth-back': 'separate building, bridge + truss to the deck read; ribs read depth; opening faces away', 'notReadable': 'the parking mark inside the dark hangar; shown by the sections / plan only'},
     'shipFit': {k: {kk: v[kk] for kk in ('size', 'door', 'park', 'load', 'decidingNarrowest')} for k, v in FIT['fit'].items()}, 'offStationDock': FIT['offStationDock'],
     'forEngineering': {'E644-01': 'isolated import of the FBX under the outer_hub root at (-14900, 6000, -205) cm, no rotation; W04 grey slots; no collision', 'E644-02': 'same-camera 720p / 1080p capture of arrival (and the berth eye looking back west) to confirm both berths read', 'E644-03': 'hangar approach route: ships coming along the S0 corridor must leave its north edge west of x -161; route is engineering\'s call', 'E644-04': 'K-01 boarding / cargo work envelope is missing in the installed data (only BoardingPressureDoor); please provide it to close the K-01 loading check', 'E644-05': 'off-station dock (assumed 80 x 24 m, east side) has no passage to the hall; formal docking play and passage are engineering\'s'},
     'notDone': ['no assembly / collision / parking / save change', 'CPU frames only (no engine capture)', 'parking mark inside not readable at 720p (dark interior)']}
HP = os.path.join(ROOT, 'handoff-main644-neighbour-hangar.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
