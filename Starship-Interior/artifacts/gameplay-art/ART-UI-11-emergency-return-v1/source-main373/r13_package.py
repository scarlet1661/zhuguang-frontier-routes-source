# ART-UI-11 MAIN373 (Claude): freezes work-main373 into staging-main373 (refuses to overwrite). Ships the session, data, checks, notes (frame map,
# fields), source and the board - no picture and no copy of one: frames stay in staging-main363 / 364 / 366 (SHA against their SHA256SUMS), in
# Crew368/shipping (Session369 list), Session370/shipping (Session371), Session372/terminal/shipping (Session372) and Session373/shipping (Session373),
# referenced by path. Checks first: ArtRequests / receipts / originals lists (r13_asks.py), copy rules, earlier packages unchanged (staging-main372
# included), every check passed, the page references exactly the listed frames.
# Usage: python r13_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main373'), os.path.join(K, 'work-main373'), os.path.join(K, 'staging-main373')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
exec(open(os.path.join(SRC, 'r13_asks.py'), encoding='utf-8').read())
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main339r1': '87af707a80f68faf16246214bf893bc9a24bdfe5adebda03834abd59402b2f95', 'staging-main341': 'ba8eb4a918baf7e3526bd26007f480558c305e011aac137bdc39948d1846740a',
          'staging-main342': '99bbabaed3f94c5228f665e8caa769987a6fad8b8e8d02bbb830acf5dd0b940f', 'staging-main343': '524943155b407fd74ca854e42f8b1d134c99572ca4410c51a5b44c98ea4c875d',
          'staging-main344': 'a215093f6ab5eb728c5ab135e6b48ce361624b181a611057247d487f797e3614',
          'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b',
          'staging-main357r1': 'fe61b3a702d0df2af14f84c64e8fdc15ecc4b0e3fc7ef4d5f3dc1f244f97c3e1', 'staging-main357r2': '1f4b09dd5e443d6ba154d3d6d9da7d9ed3e5272a83ff62d693cb6d030d438cdd',
          'staging-main359': 'c1b645cc6c5202f7f840404b7ee2846b56fe8a859b465e30a182add29b89c825', 'staging-main359r1': '7a8fa3a88e8e47be2972dd92ba5709e18835727c5e93e2edc416ebf238ac8a1e',
          'staging-main360': 'c5b1715f712260c614ac8334bedc8982618736e8b3aa0696ecb328308cd3048a', 'staging-main361': 'ea41f2397515ec33c1654d9b11822bdb1879dc8d81b3ca0a08f2e463b3d50493',
          'staging-main362': 'dd993ce9814fdd0cd0de5701776ac10dee0f9b67141391127cca500d781c4b24', 'staging-main363': '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0',
          'staging-main364': '31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a', 'staging-main366': 'f174a20339288eb09ca9859a3bdd1ea22b6bf674d52e36f71b2db393e7f8218c',
          'staging-main367': '84ba378b5b41aa401ae6fd997c08ab953295bd54c2677c7b66a3b2e37b73e217', 'staging-main368': '4fd100b67fda69283f1d027ae06296541565539774ff003656e13fb2af599210',
          'staging-main369': '9b91f050161a67c876a73f352d8b6269dbef3b69da5389ad6fd3de76bf41e697', 'staging-main371': '932ef5af8d674983050949f6ab157d84523355e08064b0e2a2800248f89a93cc',
          'staging-main372': 'aa1b2cb55f9eb1d2ab0dcf324978ea65e653145758f2d6b8829dd899fd1ba94f'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
REF = ('staging-main363', 'staging-main364', 'staging-main366')
SUMS = {p: {l[66:]: l[:64] for l in open(os.path.join(K, p, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()} for p in REF}
rc = json.load(open(os.path.join(W, 'r13-check.json'), encoding='utf-8')); hc = json.load(open(os.path.join(W, 'data', 'html-check.json'), encoding='utf-8'))
sh = json.load(open(os.path.join(W, 'shots', 'r13-shots.json'), encoding='utf-8'))
assert rc['passed'] and hc['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
CMDS = ('hire', 'dismiss', 'assist', 'standby', 'parts', 'no_parts', 'drive_send_starboard', 'drive_cancel@going', 'drive_cancel@arrived', 'drive_authorize')
FLOWS = ('side', 'main', 'mainFailReopen', 'supplyFailReopen', 'buyDouble', 'acceptance', 'crewReturn', 'crewDirect', 'crewPage', 'hireDoubleAndReopen', 'crew', 'crewRetry',
         'reopenLabel', 'crewNoTakeover', 'consoleClicks', 'consoleEsc', 'direct', 'digit6', 'keyboard', 'labels', 'driveRetryInput', 'digit5:{t}:t-unload',
         'digit5:{t}:t-crew-unload', 'n36701:{t}:c', 'n36701:{t}:k', 'driveFail:{t}:c', 'driveFail:{t}:k', 'workerFail', 'repeatInput', 'n372', 'n373') + tuple('native:{t}:%s:%s' % (c, l) for c in CMDS for l in 'ck')
assert all(sh['run'].get(k.format(t=t) if '{t}' in k else '%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')), 'flows not run'
NATIVE = sum(1 for k in sh['run'] if k.startswith('native:'))
assert NATIVE == 40, NATIVE
X = json.load(open(os.path.join(W, 'data', 'r13.json'), encoding='utf-8')); D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
assert not os.path.exists(OUT), 'staging-main373 exists (frozen)'
OL = {('Crew368', '%s-%d.png' % (i['id'], i['height'])): i['sha256'] for i in _o['images']}
OL.update({('Session370', '%s-%d.png' % (os.path.basename(i['path'])[:-4], i['height'])): i['sha256'] for i in _o1['images']})
OL.update({('Session372', '%s-%d.png' % (os.path.basename(i['path'])[:-4], i['height'])): i['sha256'] for i in _o2['images']})
OL.update({('Session373', '%s-%d.png' % (os.path.basename(i['path'])[:-4], i['height'])): i['sha256'] for i in _o3['images']})
EVD = {'Crew368': ('Crew368', 'shipping'), 'Session370': ('Session370', 'shipping'), 'Session372': ('Session372', 'terminal', 'shipping'), 'Session373': ('Session373', 'shipping')}
refs = {p: [] for p in REF + tuple(EVD)}
for f, m in X['images'].items():
    pkg = m['package']
    if pkg in EVD:
        p_ = os.path.normpath(os.path.join(OUT, m['ref'])); assert p_.startswith(os.path.join(UL, 'Automation', 'Evidence', *EVD[pkg])), p_
        assert OL[(pkg, '%s-%s.png' % (m['file'][:-4], m['ref'].split('/')[-2]))] == m['sha256'] == sha(p_), f
    else: assert m['ref'] == '../%s/player/%s' % (pkg, m['file']) and SUMS[pkg]['player/' + m['file']] == m['sha256'] == sha(os.path.join(K, pkg, 'player', m['file'])), f
    refs[pkg].append(m['ref'])
refs = {p: sorted(set(v)) for p, v in refs.items()}
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read()
found = set(re.findall(r'(?:\.\./staging-main36[346]/)?player/[\w\-]+\.png', html)) | set(re.findall(r'(?:\.\./){5}Starship-Unreal-Lab/Automation/Evidence/(?:Crew368/shipping|Session370/shipping|Session372/terminal/shipping|Session373/shipping)/(?:720|1080)/[\w\-]+\.png', html))
want = {r_ for p in refs for r_ in refs[p]}
assert found == want, found ^ want
assert len(refs['Crew368']) == 38 and len(refs['Session370']) == 10 and len(refs['Session372']) == 8 and len(refs['Session373']) == 20 and not any('takeover-console-after' in r_ or 'mine-settlement-ledger' in r_ for p in refs for r_ in refs[p])
assert not any(f.endswith('.png') and f.startswith(('crew-', 'worker-', 'takeover-', 'player-', 'mine-')) for dp, _, fs in os.walk(W) if 'shots' not in dp for f in fs), 'originals must not be copied'
for d_ in ('data', 'source-main373'): os.makedirs(os.path.join(OUT, d_))
for f in ('session-states.json', 'r13.json', 'html-check.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'r13-check.json'), os.path.join(OUT, 'data', 'r13-check.json')); shutil.copy2(os.path.join(W, 'shots', 'r13-shots.json'), os.path.join(OUT, 'data', 'r13-shots.json'))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main373', f))
BOARD = 'm373-01-石脊结算收口.png'
for f in ('session.html', 'frame-map.md', 'r13-fields.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequests': sha(AR), 'artRequestsHeads': HEADS3, 'copyRules': sha(RULES), 'receipt373': RECEIPT373,
           'frames': {p: len(refs[p]) for p in refs}, 'newFrames': 0, 'copiedFrames': 0, 'entry': 'session.html', 'map': 'frame-map.md', 'chapters': D['chapters'],
           'merged373': {'t-crew-landed': 'mine-landed', 't-crew-arrive': 'mine-arrived', 't-crew-fail': 'mine-delivery-failed', 't-crew-unload': 'mine-unloading',
                         't-crew-transit': 'mine-cargo-in-transit', 't-crew-returning': 'mine-cargo-returning', 't-crew-ready': 'mine-unloaded-ready',
                         'c-receipt': 'mine-BR001-receipt', 'c-receipt-history': 'mine-settlement-history', 'r-settled-first': 'mine-settled-reopen-first'},
           'merged372': {'c-taken (720 + 1080)': 'takeover-console-12', 'c-taken-wfail': 'player-completion-failed', 'c-tretried': 'player-completion-retried',
                         'r-tretried-first': 'player-completed-reopen-first'},
           'kept371': {'c-bypass-wfail': 'worker-completion-failed', 'c-done-x': 'worker-completion-retried', 'r-wdone-first': 'worker-completed-reopen-first',
                       'c-tdone': 'takeover-completed-console', 'r-tdone-first': 'takeover-completed-reopen-first'},
           'notUsed': {'Session370/shipping/720/takeover-console-after.png': X['session371']['excluded']['takeover-console-after-720'],
                       'Session370/shipping/1080/takeover-console-after.png': X['session371']['excluded']['takeover-console-after-1080'], **X['session372']['notUsed'],
                       **X['session373']['notUsed'], **X['crew368']['unused']},
           'stillMissing': ['派人档离港预留工资、派人档补给页等历史前段', '自修档（2536）石脊段（Session373 只拍派人档历史链，不借用）', '正在隔离 / 完工拒写时离座接手', '首屏进入船内到入座的过程'],
           'nativeParallel': {'commands': list(CMDS), 'layers': ['checkpoint', 'commit'], 'browserChecks': NATIVE},
           'frozenVerified': FROZEN, 'checks': {'frames': rc['checks'], 'session': hc['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN373 · Session372 / 373 原图一次收口（候选）\n\n'
    '- `session.html`：连续验收会话。Session372（919 验收档：接手诊断台、玩家完工拒写）与 Session373（派人档历史链：石脊落坪、交付拒写 / 重试、卸货归位、BR-001 结算单、结算后首屏）各按状态、档位与 SHA 引用，不混档。须与 `staging-main363`、`staging-main364`、`staging-main366` 放在同一目录，并保留工程证据目录 `Starship-Unreal-Lab/Automation/Evidence/` 下的 `Crew368/shipping/`、`Session370/shipping/`、`Session372/terminal/shipping/`、`Session373/shipping/`。本包不含也不复制任何画面：363 主线 %d 张、364 派人档 %d 张、366 派人档前段 %d 张、Crew368 %d 张、Session371 %d 张、Session372 %d 张、Session373 %d 张。\n'
    '- `frame-map.md`：连续验收顺序、每个状态两档的画面与档、原图用途、缺图清单（由数据生成）。\n'
    '- `r13-fields.md`：依据、合并内容、未用与仍缺、检查、开发日志。招聘 / 派工命令映射未变，见 `staging-main369/crew-entry-map.md`。\n'
    '- `%s`：对照板。\n'
    '- `data/`：画面检查 %d 项、会话检查 %d 项、浏览器检查 %d 项，全过。\n'
    '- `source-main373/`：可复现脚本。\n' % (len(refs['staging-main363']), len(refs['staging-main364']), len(refs['staging-main366']), len(refs['Crew368']), len(refs['Session370']), len(refs['Session372']), len(refs['Session373']), BOARD, rc['checks'], hc['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; frames by path', {p: len(refs[p]) for p in REF}, '; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
