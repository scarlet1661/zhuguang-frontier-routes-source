# MAIN663 packaging (stop case): re-check ArtRequests, build stopped-roof-panel-p0.building (section sheet + data + source, NO fbx), SHA256SUMS, rename, handoff.
# Usage: python f1_package.py <ArtRequests mtime>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); mt = lambda: datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S')
assert mt() == sys.argv[1], ('ArtRequests changed', mt()); assert '## MAIN663 · 红隼风挡上方前顶盖板（给 Claude）' in open(AR, encoding='utf-8').read()
ROOT = os.path.join(GA, 'ART-K01-01-exterior-refinement-v1'); DST = os.path.join(ROOT, 'stopped-roof-panel-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
SV = jl(os.path.join(HERE, 'sv', 'survey.json')); SV['partsNearbyCount'] = len(SV.pop('partsNearby')); json.dump(SV, open(os.path.join(BLD, 'data', 'survey.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for a, b in (('out/roof-section-limit.png', 'views/roof-section-limit.png'), ('out/limit-metrics.json', 'data/limit-metrics.json'), ('bd/check-report.json', 'data/check-report.json'), ('bd/build-report.json', 'data/build-report.json'),
             ('rnd/render-record.json', 'data/render-record.json'), ('README.md', 'README.md'), ('a1_survey.py', 'source/a1_survey.py'), ('b1_build_bl.py', 'source/b1_build_bl.py'), ('c1_check.py', 'source/c1_check.py'),
             ('d1_scene_bl.py', 'source/d1_scene_bl.py'), ('e1_section.py', 'source/e1_section.py'), ('f1_package.py', 'source/f1_package.py')): cp(a, b)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f or f.endswith('.fbx') for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
assert mt() == sys.argv[1], 'ArtRequests changed during packaging'
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); LM = jl(os.path.join(HERE, 'out', 'limit-metrics.json')); CK = jl(os.path.join(HERE, 'bd', 'check-report.json')); BR = jl(os.path.join(HERE, 'bd', 'build-report.json'))
H = {'schema': 'main663-handoff/1', 'task': 'MAIN663 K-01 front roof cover panel above the windshield (one attempt)', 'author': 'Claude', 'date': '2026-11-19',
     'basis': "ArtRequests MAIN663 (read last at file time %s) and the user's instruction of 2026-11-19; no contract file" % sys.argv[1], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'sheet': 'views/roof-section-limit.png', 'fbx': 'none (stop case)'},
     'verdict': 'stopped: at the native 720p approach frame the trial panel reads only as a 1 px outline (%d px change > 6 levels, %d > 15); panel / pressed-edge height not readable' % (LM['frame']['changedPxOver6'], LM['frame']['changedPxOver15']),
     'limit': {'cause': 'projection, not clearance', 'scale': LM['scale'], 'recessMaxCm': 4.0, 'needed': 'about 3x the relief or bevel width (~12 cm deep or 25-30 cm wide bevels) for ~3 px', 'clearanceBehindWhereRecessedCm': CK['clearanceBehind']['minWhereRecessedCm']},
     'trial': {'design': BR['design'], 'candidateSha256NotDelivered': BR['candidate']['sha256'], 'checksAllPassed': CK['allPassed'], 'newTriangles': BR['newTriangles']},
     'notDone': ['no FBX / change list / rollback delivered (brief: only when the native frame reads)', 'no second piece', 'no engine import or capture']}
HP = os.path.join(ROOT, 'handoff-main663-roof-panel.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
