# Packaging of the C-03 loading plan analysis: re-check ArtRequests, build analysis-c03-loading-p0.building, SHA256SUMS, rename, handoff.
# Usage: python c1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
ROOT = os.path.join(GA, 'ART-LAYOUT-634-port-berths'); DST = os.path.join(ROOT, 'analysis-c03-loading-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('views', 'data', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, a), os.path.join(BLD, *b.split('/')))
cp('c03-loading-plan.png', 'views/c03-loading-plan.png'); cp('c03-loading-analysis.json', 'data/c03-loading-analysis.json'); cp('README.md', 'README.md')
for f in ('b1_route.py', 'c1_package.py'): cp(f, 'source/' + f)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); A = json.load(open(os.path.join(HERE, 'c03-loading-analysis.json'), encoding='utf-8'))
H = {'schema': 'c03-loading-handoff/1', 'task': A['task'], 'author': 'Claude', 'date': '2026-11-18', 'basis': "the user's direct instruction after MAIN640 (ArtRequests read at file time %s); no contract" % mt,
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'plan': 'views/c03-loading-plan.png'},
     'recommendation': 'keep the existing heading: carts go lane -> 02 strip -> round the tail (13.17 m) -> port lift -> round the bow (16.27 m) -> lane, inside the fence, outside 01 / 03; narrowest = lift interface 2.20 m',
     'narrowest': A['narrowest'], 'routeLengthM': A['routeLengthM'], 'pendingEngineering': A['pendingEngineering'], 'notDone': A['notDone']}
HP = os.path.join(ROOT, 'handoff-c03-loading-analysis.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
