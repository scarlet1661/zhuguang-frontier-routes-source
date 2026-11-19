# MAIN651 packaging: re-check ArtRequests, build analysis-west-hangar-loading-p0.building, SHA256SUMS, rename, handoff.  Usage: python c1_package.py <ArtRequests mtime>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
AR = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); mt = lambda: datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S')
assert mt() == sys.argv[1], ('ArtRequests changed', mt()); assert '给 Claude：一版北辰西邻库库内装卸平面' in open(AR, encoding='utf-8').read()
ROOT = os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1'); DST = os.path.join(ROOT, 'analysis-west-hangar-loading-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('data', 'views', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, *a.split('/')), os.path.join(BLD, *b.split('/')))
for a, b in (('pl/loading-plan.json', 'data/loading-plan.json'), ('sh/plan-c03-snowy-owl.png', 'views/plan-c03-snowy-owl.png'), ('sh/plan-k01-kestrel.png', 'views/plan-k01-kestrel.png'), ('sh/loading-table.png', 'views/loading-table.png'),
             ('README.md', 'README.md'), ('a1_plan.py', 'source/a1_plan.py'), ('b1_sheets.py', 'source/b1_sheets.py'), ('c1_package.py', 'source/c1_package.py')): cp(a, b)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
assert mt() == sys.argv[1], 'ArtRequests changed during packaging'
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); R = json.load(open(os.path.join(DST, 'data', 'loading-plan.json'), encoding='utf-8'))
H = {'schema': 'main651-handoff/1', 'task': 'MAIN651 北辰 west neighbour hangar: in-hangar loading plan (plan analysis only)', 'author': 'Claude', 'date': '2026-11-18',
     'basis': "user's instruction of 2026-11-18 and ArtRequests MAIN651 (read last at file time %s); no contract file" % sys.argv[1], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1}, 'verdict': R['verdict'], 'conditions': R['conditions'], 'zone': R['zone'],
     'points': [{k: p[k] for k in ('ship', 'what', 'siteM', 'minClearM', 'limitedBy', 'old') if k in p} for p in R['points']],
     'worst': {'C03': {'loaded': R['routes']['C03']['loadedWorst'], 'empty': R['routes']['C03']['emptyWorst']}, 'K01': {'loaded': R['routes']['K01']['loadedWorst'], 'empty': R['routes']['K01']['emptyWorst']}, 'crew': {k: {'minClearM': v['minClearM'], 'limitedBy': v['limitedBy']} for k, v in R['crew'].items()}},
     'interfaces': R['interfaces'], 'missing': R['missing'],
     'forEngineering': {'E651-01': 'decide the back-wall door opening (y 63-67, 4 x 4 m) in the hangar candidate', 'E651-02': 'C03 bindings routes: move receive keys and the t = 0 key to the new points (ship-local cm in the table); check the ground-flap sweep 0.18 m from the waiting rover',
                        'E651-03': 'K01: replace the default hard-coded rig with a custom cargo track through the new points (Unity ship metres in the table)', 'E651-04': 'measure the K01 hull outline at the nose strip and the boarding-mechanism sweep'},
     'notDone': ['no model, collision, parking, cargo-route or save change', 'no capture', 'operations stay closed']}
HP = os.path.join(ROOT, 'handoff-main651-west-hangar-loading.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
