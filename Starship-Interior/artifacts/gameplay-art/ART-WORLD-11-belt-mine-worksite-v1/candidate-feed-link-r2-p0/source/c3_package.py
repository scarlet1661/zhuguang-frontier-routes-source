# MAIN659 packaging: re-check ArtRequests, verify the FBX, build candidate-feed-link-r2-p0.building, SHA256SUMS, rename, handoff.  Usage: python c3_package.py <ArtRequests mtime>
import os, sys, json, shutil, hashlib, datetime, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); mt = lambda: datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S')
assert mt() == sys.argv[1], ('ArtRequests changed', mt()); assert '## MAIN659 · 砾环采面至破碎机的运料连接（给 Claude）' in open(AR, encoding='utf-8').read()
FB = os.path.join(HERE, 'out', 'fbx', 'SM_W11_FeedLink_Grey.fbx'); d = K.read(FB); g = [x for x in [n for n in d['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
LAY = jl(os.path.join(HERE, 'bd', 'layout.json')); assert int((K.value(g.one('PolygonVertexIndex').props[0]) < 0).sum()) == LAY['triangles'] == 996
import numpy as np
VR = K.value(g.one('Vertices').props[0]).reshape(-1, 3); site = VR[:, [1, 0, 2]] / 100.0; TT = np.load(os.path.join(HERE, 'bd', 'tris_m.npy')).reshape(-1, 3)
assert np.allclose(site.min(0), TT.min(0), atol=1e-3) and np.allclose(site.max(0), TT.max(0), atol=1e-3), (site.min(0), TT.min(0))     # FBX raw (y, x, z) cm = site metres
ROOT = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); DST = os.path.join(ROOT, 'candidate-feed-link-r2-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
cp('out/fbx/SM_W11_FeedLink_Grey.fbx', 'fbx/SM_W11_FeedLink_Grey.fbx'); cp('out/blend/FeedLink_R2_Grey.blend', 'blend/FeedLink_R2_Grey.blend')
for a, b in (('bd/layout.json', 'data/layout.json'), ('bd/check.json', 'data/check.json'), ('rt/routes.json', 'data/routes.json'), ('srch/transfer-search.json', 'data/transfer-search.json'), ('out/sheets/frame-metrics.json', 'data/frame-metrics.json'),
             ('out/rnd/render-record.json', 'data/render-record.json'), ('sc/scene-sources.json', 'data/scene-sources.json'), ('out/sheets/pair_berth-wide_720.png', 'views/pair_berth-wide_720.png'), ('out/sheets/pair_approach-near_720.png', 'views/pair_approach-near_720.png'),
             ('out/sheets/composite_berth-wide_720.png', 'views/composite_berth-wide_720.png'), ('out/sheets/composite_approach-near_720.png', 'views/composite_approach-near_720.png'), ('out/sheets/feed-link-plan-section.png', 'views/feed-link-plan-section.png'),
             ('rt/sketch_berth-wide.png', 'views/sketch_berth-wide.png'), ('rt/sketch_approach-near.png', 'views/sketch_approach-near.png'), ('vis/visibility-berth.png', 'views/visibility-berth.png'), ('README.md', 'README.md')): cp(a, b)
for cam in ('berth-wide', 'approach-near'):
    for st in ('before', 'after'): cp('out/rnd/feed_%s_%s_720.png' % (cam, st), 'views/feed_%s_%s_720.png' % (cam, st))
for f in ('a0_list_bl.py', 'a1_dump_bl.py', 'a2_scene.py', 'a3_vis.py', 'a4_search.py', 'a5_routes.py', 'a6_build.py', 'a7_check.py', 'b1_export_bl.py', 'b2_frames_bl.py', 'c1_composite.py', 'c2_plan.py', 'c3_package.py'): cp(f, 'source/' + f)
BIND = {'task': 'MAIN659 feed link R2 greybox', 'proposal': {'newRow': 'belt_mine/feedlink659 (proposal only, not installed)', 'asset': 'fbx/SM_W11_FeedLink_Grey.fbx', 'locationUeCm': [0, 0, 0], 'axes': 'identity', 'scale': 1.0, 'collision': 'none (appearance greybox; query pieces unchanged)'},
        'slots': [{'index': 0, 'name': 'MI_W04_GreyStructure', 'installedInstance': 'MI_W11_MineShell', 'triangles': LAY['trianglesBySlot']['MI_W04_GreyStructure']}, {'index': 1, 'name': 'MI_W04_GreyDark', 'installedInstance': 'MI_W11_MineFrame', 'triangles': LAY['trianglesBySlot']['MI_W04_GreyDark']}],
        'fbxFrame': 'raw (x, y, z) cm = site (UE y, UE x, z) metres x 100 (W04 author frame, pivot site origin)', 'displayPiece': 'not made: the berth original cannot read the ore entering the hopper (HUD tab bar)'}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
assert mt() == sys.argv[1], 'ArtRequests changed during packaging'
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); CK = jl(os.path.join(HERE, 'bd', 'check.json')); FM = jl(os.path.join(HERE, 'out', 'sheets', 'frame-metrics.json'))
H = {'schema': 'main659-handoff/1', 'task': 'MAIN659 belt mine face -> crusher feed link, R2 greybox (attempt 1 of 2)', 'author': 'Claude', 'date': '2026-11-19',
     'basis': "ArtRequests MAIN659 (read last at file time %s); user's choice 'build R2 greybox' after the pre-model sketch; no contract file" % sys.argv[1], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W11_FeedLink_Grey.fbx', 'sha256': sha(FB), 'triangles': 996}},
     'verdict': {'geometry': 'feasible: every leg / tower / support clear of the installed scene and the conservative solids, narrowest 1.46 m (gallery 2 to the crew-module south cap envelope)',
                 'berthReadability': 'NOT readable to the hopper: gallery 4 runs in the top ~40 px and its end / the hopper (projected ~(147, 38)) lie under the top-left HUD tab bar; pickup, tower 0, tower 1, galleries 1-2 and tower 2 read',
                 'approach734': 'original gantry still recognisable, but a gallery now crosses its top edge and the 44 m tower 2 stands by its west leg', 'displayPiece': 'not made (MAIN659: only when the half-finished frame reads)',
                 'firstBreak': {'what': 'crusher top hopper and the end of gallery 4 hidden by the berth HUD tab bar (航行 / 靠港 / 作业)', 'siteM': [0.0, 126.5, 35.0], 'pixel720': [147, 38], 'photo': 'Starship-Unreal-Lab/Automation/Evidence/BerthContact641/terminal/shipping/720/berth-wide.png'}},
     'route': {'pickup': LAY['pickup'], 'towers': LAY['towers'], 'legs': LAY['legs'], 'head': LAY['head']}, 'narrowest': CK['narrowest'][:6], 'frames': FM,
     'backup': 'installed conveyor 001 is the crusher OUTPUT line (crusher side y 104-108 z 22.5-28 up to the gantry side y 80-82 z 31-35); it does not feed the crusher, so there is no feed-mouth contact to check',
     'forEngineering': {'E659-01': 'decide: close MAIN659 on the HUD break, or allow a second attempt with a different berth framing / HUD-safe destination', 'E659-02': 'if continued: isolated import at (0, 0, 0) with MineShell / MineFrame and a Shipping capture of both original cameras'},
     'notDone': ['no display piece', 'no engine import / capture', 'no collision / query change', 'no ore animation']}
HP = os.path.join(ROOT, 'handoff-main659-feed-link-r2.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
