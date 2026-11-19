# MAIN662 packaging: re-check ArtRequests, summarise the ray file, build review-loadout-handover-p0.building, SHA256SUMS, rename, handoff.  Usage: python d1_package.py <ArtRequests mtime>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); mt = lambda: datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S')
assert mt() == sys.argv[1], ('ArtRequests changed', mt()); assert '## MAIN662 · 砾环进料线收口与装船出料端（给 Claude）' in open(AR, encoding='utf-8').read()
R = jl(os.path.join(HERE, 'handover-rays.json')); S = {'camera': R['camera'], 'scene': R['scene'], 'rule': 'sample on camera-facing faces every 0.35 m, offset 3 cm; seen = in frame, not under the HUD boxes, first hit is the sample itself'}
for k, v in R.items():
    if isinstance(v, dict) and 'detail' in v:
        S[k] = {kk: vv for kk, vv in v.items() if kk != 'detail'}
        if k.startswith('001 head end face'): S[k]['detail'] = v['detail']
g = R['001 gallery whole (|x| <= 2.5, z > 22)']['detail']; seen = [r for r in g if r['seen']]; last = min(seen, key=lambda r: r['site'][1]); S['001 last visible point'] = last
ROOT = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); DST = os.path.join(ROOT, 'review-loadout-handover-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
json.dump(S, open(os.path.join(BLD, 'data', 'handover-visibility.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
for a, b in (('out/handover-annotated.png', 'views/handover-annotated.png'), ('sv/pieces.json', 'data/installed-pieces.json'), ('sv/survey.json', 'data/survey.json'), ('README.md', 'README.md'),
             ('a1_survey.py', 'source/a1_survey.py'), ('a2_parts.py', 'source/a2_parts.py'), ('b1_vis_bl.py', 'source/b1_vis_bl.py'), ('c1_annotate.py', 'source/c1_annotate.py'), ('d1_package.py', 'source/d1_package.py')): cp(a, b)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
assert mt() == sys.argv[1], 'ArtRequests changed during packaging'
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt'))
EV = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'BerthContact641', 'terminal', 'shipping', '720', 'berth-wide.png')
H = {'schema': 'main662-handoff/1', 'task': 'MAIN662 belt mine: where the ore leaves conveyor 001 and enters loader gantry 000, seen from the berth', 'author': 'Claude', 'date': '2026-11-19',
     'basis': "ArtRequests MAIN662 (read last at file time %s) and the user's instruction of 2026-11-19; no contract file" % sys.argv[1], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'image': 'views/handover-annotated.png', 'photo': {'path': rel(EV), 'sha256': sha(EV)}},
     'verdict': 'closed: the 001 outlet (gallery head end at (0, 80.4, z 31-35), inside the north end of the 000 receiving hopper) is hidden by 000; the player sees the yellow gallery disappear into the dark hopper at y ~89.3 (720p ~(240, 101)); no visible gap, no chute or hopper made',
     'outlet001': {'siteM': [0.0, 80.41, '31-35'], 'endFaceSeen': '%d / %d' % (S['001 head end face (y 80.45)']['seen'], S['001 head end face (y 80.45)']['samples']), 'last6mSeen': '%d / %d' % (S['001 gallery head (last 6 m, y <= 86.5)']['seen'], S['001 gallery head (last 6 m, y <= 86.5)']['samples']), 'firstBlocker': '000 (receiving hopper + beam)'},
     'receiver000': {'box': {'x': [-7, 7], 'y': [64.876, 81.0], 'z': [25.678, 34.0]}, 'seen': '%d / %d' % (S['000 receiving hopper (x +-7, y 64.9-81, z 25.7-34)']['seen'], S['000 receiving hopper (x +-7, y 64.9-81, z 25.7-34)']['samples'])},
     'lastVisible001': {'siteM': last['site'], 'px720': last['px']},
     'note': 'the 000 spout tip (0, 60.3, 14.1), 720p ~(358, 208), is visible and ends ~16 m above the berth north deck edge; outside this hand-over scope, not touched',
     'parts': {'001': 'candidate-connections-p1/fbx/SM_W04_Mine_Conveyor.fbx (visualAsset /Game/World428/Connections577/Meshes/SM_W04_Mine_Conveyor)', '000': 'candidate-gantry-legs-p0/fbx/SM_W04_Mine_LoaderGantry.fbx (visualAsset /Game/World428/Gantry619/Meshes/SM_W04_Mine_LoaderGantry)'}}
HP = os.path.join(ROOT, 'handoff-main662-loadout-handover.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
