# MAIN648 packaging (proposal only): re-check ArtRequests, build proposal-east-dock-passage-p0.building, SHA256SUMS, rename, handoff.
# Usage: python d1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); jl = lambda p: json.load(open(p, encoding='utf-8'))
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
assert '给 Claude（东侧接驳）' in open(AR, encoding='utf-8').read()
ROOT = os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1'); DST = os.path.join(ROOT, 'proposal-east-dock-passage-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
for a, b in (('pp/passage-proposal.json', 'data/passage-proposal.json'), ('wk/walk.json', 'data/walk.json'), ('pp/eye-report.json', 'data/eye-report.json'), ('scn/scene.json', 'data/scene.json'),
             ('pp/passage-plan.png', 'views/passage-plan.png'), ('pp/passage-section.png', 'views/passage-section.png'), ('pp/passage-eye.png', 'views/passage-eye.png'), ('pp/eye_break_720.png', 'views/eye_break_720.png'), ('README.md', 'README.md')): cp(a, b)
for f in ('a1_scene.py', 'b1_walk.py', 'c1_plan.py', 'c2_section.py', 'b2_eye_bl.py', 'c3_eye.py', 'd1_package.py'): cp(f, 'source/' + f)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); P = jl(os.path.join(HERE, 'pp', 'passage-proposal.json'))
H = {'schema': 'main648-handoff/1', 'task': 'MAIN648 北辰 east off-station dock -> public hall walking connection (stopped at proposal: installed walls must be cut)', 'author': 'Claude', 'date': '2026-11-18',
     'basis': "user's instruction of 2026-11-18 and ArtRequests MAIN648 (read last at file time %s); no contract file" % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'modelled': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1}, 'facts': P['facts'], 'routeSiteM': P['routeSiteM'],
     'forEngineering': {'E648-01': 'choose option A (one 2.0 x 2.5 m opening in the connector east wall y 73-75 + 3 risers, shares S0) or option B (cut the terminal east wing + the hall east wall); both change installed walls', 'E648-02': 'ship-side airlock height and interface wait for the ship type; the deck side lands at -2.05', 'E648-03': 'if A is chosen, the S0 operating rule (shared door / walkway) is engineering\'s call'},
     'notDone': ['no greybox (installed walls must be cut first)', 'no engine capture', 'no change to S0, west hangar, tanks or runtime rules']}
HP = os.path.join(ROOT, 'handoff-main648-east-dock-passage.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
