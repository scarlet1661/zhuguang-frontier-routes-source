# MAIN634 packaging: re-check ArtRequests, build discussion-p0.building, SHA256SUMS, rename, handoff.
# Usage: python e1_package.py <ArtRequests mtime as read just before packaging>
import os, sys, json, shutil, hashlib, datetime, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == sys.argv[1], ('ArtRequests changed', mt)
T_ = open(AR, encoding='utf-8').read(); assert '## MAIN634 · 石脊露天作业坪与北辰机库入口布局讨论稿' in T_ and '转 MAIN634 的石脊露天货运泊位试排' in T_
ROOT = os.path.join(GA, 'ART-LAYOUT-634-port-berths'); DST = os.path.join(ROOT, 'discussion-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d_ in ('views', 'data', 'source'): os.makedirs(os.path.join(BLD, d_))
cp = lambda a, b: shutil.copyfile(os.path.join(HERE, a), os.path.join(BLD, *b.split('/')))
for a, b in (('shiji-yard-layout-sheet.png', 'views/shiji-yard-layout-sheet.png'), ('photo_annotated.png', 'views/shiji-photo-annotated.png'), ('plan_layout.png', 'views/shiji-plan-layout.png'),
             ('plan_measured.png', 'views/shiji-plan-measured.png'), ('beichen-hangar-door-survey.png', 'views/beichen-hangar-door-survey.png'),
             ('layout-record.json', 'data/layout-record.json'), ('pose.json', 'data/pose.json'), ('beichen-inventory.json', 'data/beichen-inventory.json'), ('README.md', 'README.md')): cp(a, b)
for f in ('a2_plan.py', 'a4_feat.py', 'a5_pnp.py', 'b1_layout.py', 'b2_beichen.py', 'e1_package.py'): cp(f, 'source/' + f)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f or f.endswith('.npy') for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == sys.argv[1], ('ArtRequests changed during packaging', mt2)
for k in range(30):
    try: os.rename(BLD, DST); break
    except PermissionError: time.sleep(3)
assert os.path.exists(DST); S_ = sha(os.path.join(DST, 'SHA256SUMS.txt')); REC = json.load(open(os.path.join(HERE, 'layout-record.json'), encoding='utf-8')); INV = json.load(open(os.path.join(HERE, 'beichen-inventory.json'), encoding='utf-8'))
H = {'schema': 'main634-handoff/1', 'task': 'MAIN634 石脊 open-air cargo parking trial layout + 北辰 independent hangar door survey (discussion draft, no modelling)', 'author': 'Claude', 'date': '2026-11-18',
     'basis': 'ArtRequests MAIN634 and MAIN638 "给 Claude" (read last at file time %s) and the user\'s direct instruction of 2026-11-18; no contract file' % mt, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S_, 'files': len(files) + 1, 'mainSheet': 'views/shiji-yard-layout-sheet.png', 'backupSheet': 'views/beichen-hangar-door-survey.png'},
     'photo': REC['photo'], 'camera': REC['camera'], 'measured': REC['measured'], 'estimated': REC['estimated'],
     'forEngineering': {'E634-01': 'approach conflict: the installed approach chevrons (x -28..-17) end about 2 m from bay 01; with a ship in 01 the approach to 02 should come from the open -y side',
                        'E634-02': 'no cockpit-seat capture of 石脊 exists; capture the landing from the pilot seat to judge whether the bays and the lane read',
                        'E634-03': 'route, clearance and loading interference are engineering\'s to set; all bay / lane sizes here are estimates',
                        'E634-04': '北辰: only S0 (connector from the berth) reaches the public hall today; W / E / N have 4.1-5.0 m to the reused units, so independent hangar doors need a layout decision first'},
     'beichen': [{k: f.get(k) for k in ('id', 'face', 'passage', 'clearToNeighbourM', 'neighbour')} for f in INV['faces']],
     'notDone': ['no geometry, no assembly change, no engine import', 'formal modelling waits for the layout to be confirmed']}
HP = os.path.join(ROOT, 'handoff-main634-port-berths.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('PKG', rel(DST), len(files) + 1, S_); print('HANDOFF', rel(HP))
