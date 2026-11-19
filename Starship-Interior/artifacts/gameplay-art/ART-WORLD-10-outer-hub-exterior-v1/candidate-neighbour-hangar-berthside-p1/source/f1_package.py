# MAIN646 packaging: re-check ArtRequests and P0, verify the increment FBX, build candidate-neighbour-hangar-berthside-p1.building, SHA256SUMS, rename, handoff.
# Usage: python f1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
T_ = open(AR, encoding='utf-8').read(); assert '## MAIN646 · 北辰邻库隔离验收与作业边界' in T_ and '给 Claude：另目录只试一版泊位侧灰盒' in T_
ROOT = os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1'); P0 = os.path.join(ROOT, 'candidate-neighbour-hangar-p0'); assert sha(os.path.join(P0, 'SHA256SUMS.txt')).startswith('6dfaa5f6ca2b')
assert sha(os.path.join(HERE, 'hg', 'layout.json')) == sha(os.path.join(P0, 'data', 'layout.json'))                     # P0 hangar rebuilt bit-identically
G = jl(os.path.join(HERE, 'gl', 'gallery.json')); assert all(v == 0 for k, v in G['locks'].items() if k.startswith('vertices'))
FB = os.path.join(HERE, 'out', 'fbx', 'SM_W10_NeighbourHangar_Gallery_Grey.fbx'); d = K.read(FB); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]
PV = K.value(g.one('PolygonVertexIndex').props[0]); mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material']; assert int((PV < 0).sum()) == G['triangles'] == 336, int((PV < 0).sum())
DST = os.path.join(ROOT, 'candidate-neighbour-hangar-berthside-p1'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
cp('out/fbx/SM_W10_NeighbourHangar_Gallery_Grey.fbx', 'fbx/SM_W10_NeighbourHangar_Gallery_Grey.fbx'); cp('out/blend/NeighbourHangar_BerthSide.blend', 'blend/NeighbourHangar_BerthSide.blend')
for a, b in (('gl/gallery.json', 'data/gallery.json'), ('sh/ship-fit-r1.json', 'data/ship-fit-r1.json'), ('rnd/render-report.json', 'data/render-report.json'), ('sh/frame-metrics.json', 'data/frame-metrics.json'), ('scn/scene.json', 'data/scene.json')): cp(a, b)
for v in ('berth', 'arrival'):
    cp('sh/pair_%s_720.png' % v, 'views/pair_%s_720.png' % v)
    for s in ('before', 'after'): cp('rnd/BG_%s_%s.png' % (v, s), 'views/BG_%s_%s.png' % (v, s))
cp('sh/sightline-section.png', 'views/sightline-section.png'); cp('sh/errata-ship-fit-r1.png', 'views/errata-ship-fit-r1.png')
for f in ('a1_scene.py', 'a2_hangar.py', 'a3_gallery.py', 'b3_render_bl.py', 'b4_export_bl.py', 'c2_sheets.py', 'f1_package.py'): cp(f, 'source/' + f)
cp('README.md', 'README.md')
T = G['transform']; ROW = {'id': 'outer_hub/neighbour_hangar_gallery_grey (proposal, not installed)', 'site': 'outer_hub', 'locationUeCm': T['locationUeCm'], 'xAxisUe': T['xAxisUe'], 'yAxisUe': T['yAxisUe'], 'zAxisUe': T['zAxisUe'], 'scale': T['scale'],
       'asset': 'fbx/SM_W10_NeighbourHangar_Gallery_Grey.fbx', 'mountWith': 'the P0 piece fbx/SM_W10_NeighbourHangar_Grey.fbx of candidate-neighbour-hangar-p0 (same pivot and transform)', 'collision': 'none (appearance greybox, operations closed)', 'slots': G['slots']}
json.dump(ROW, open(os.path.join(BLD, 'data', 'assembly-transform.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); FIT1 = jl(os.path.join(HERE, 'sh', 'ship-fit-r1.json')); V = G['berthAfterView']
H = {'schema': 'main646-handoff/1', 'task': 'MAIN646 berth-side increment for the 北辰 neighbour hangar (tower + roof maintenance gallery) and errata of the operations table and the airlock planar distance', 'author': 'Claude', 'date': '2026-11-18',
     'basis': "ArtRequests MAIN646 (read last at file time %s) and the user's go-ahead 'now do the increment'; no contract file" % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W10_NeighbourHangar_Gallery_Grey.fbx', 'sha256': sha(FB), 'triangles': 336}, 'transform': ROW, 'p0': {'package': rel(P0), 'sha256sums': sha(os.path.join(P0, 'SHA256SUMS.txt')), 'changed': False}},
     'locks': G['locks'], 'berthAfterView': {'frames': [{k: f[k] for k in ('depthFromBackWallM', 'visibleShare', 'screenTop720')} for f in V['frames']], 'towerEastFaceVisibleShare': V['towerEastFaceVisibleShare']},
     'judgement': 'from the berth-after eye at 720p the tower, the door panel and seven gallery frames stand staggered along the hangar depth, getting smaller towards the west door: depth reads; main item holds',
     'errata': FIT1, 'forEngineering': {'E646-01': 'isolated import of the increment FBX beside the P0 piece with the same transform; no collision', 'E646-02': 'same-camera 720p / 1080p capture of berth-after (and arrival) to confirm the staggered frames read', 'E646-03': 'operations table r1: both ships fit geometrically, neither is released by the installed routes (C-03 receive centre y 47.5, K-01 rover home y 88)'},
     'notDone': ['no engine import / capture', 'P0 package not repackaged or re-verified', 'no change to assembly, collision, parking, saves']}
HP = os.path.join(ROOT, 'handoff-main646-berthside.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
