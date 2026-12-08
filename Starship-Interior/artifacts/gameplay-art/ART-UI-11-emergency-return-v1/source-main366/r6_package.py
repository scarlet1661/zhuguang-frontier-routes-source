# ART-UI-11 MAIN366 (Claude): freezes work-main366 into staging-main366 (refuses to overwrite). Ships the session, data, checks, notes (incl. the
# crew command / field map), source and the 14 new MAIN364 originals (派人档 受损 → 船坞, byte copies, SHA = index); every other frame stays in
# staging-main363 / staging-main364 and is referenced by path (SHA checked against their SHA256SUMS). Checks first: ArtRequests / receipt
# (r6_asks.py), copy rules, earlier packages unchanged, index unchanged since the build, every check passed, references exact.
# Usage: python r6_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main366'), os.path.join(K, 'work-main366'), os.path.join(K, 'staging-main366')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
exec(open(os.path.join(SRC, 'r6_asks.py'), encoding='utf-8').read())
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
          'staging-main364': '31fb21772b678c10e772bc2e096ae26e1c3861f5f503dfcbe43151367a1b440a'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
SUMS = {p: {l[66:]: l[:64] for l in open(os.path.join(K, p, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()} for p in ('staging-main363', 'staging-main364')}
rc = json.load(open(os.path.join(W, 'r6-check.json'), encoding='utf-8')); hc = json.load(open(os.path.join(W, 'data', 'html-check.json'), encoding='utf-8'))
sh = json.load(open(os.path.join(W, 'shots', 'r6-shots.json'), encoding='utf-8'))
assert rc['passed'] and hc['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('side', 'main', 'mainFailReopen', 'supplyFailReopen', 'buyDouble', 'crewReturn', 'crewDirect', 'crewPage', 'hireDoubleAndReopen', 'crew', 'crewRetry', 'reopenLabel',
         'crewNoTakeover', 'consoleClicks', 'consoleEsc', 'direct', 'digit6', 'keyboard', 'labels', 'digit5:{t}:t-unload', 'digit5:{t}:t-crew-unload')
assert all(sh['run'].get(k.format(t=t) if '{t}' in k else '%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')), 'flows not run'
X = json.load(open(os.path.join(W, 'data', 'r6.json'), encoding='utf-8')); D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
assert sha(os.path.join(ROOT, X['index']['path'])) == X['index']['sha256'], 'index changed since the build'
IDX = json.load(open(os.path.join(ROOT, X['index']['path']), encoding='utf-8')); ISHA = {i['sha256'] for i in IDX['images']}
assert not os.path.exists(OUT), 'staging-main366 exists (frozen)'
local, refs = [], {'staging-main363': [], 'staging-main364': []}
for f, m in X['images'].items():
    if 'ref' in m:
        pkg = m['package']; assert m['ref'] == '../%s/player/%s' % (pkg, f) and SUMS[pkg]['player/' + f] == m['sha256'] == sha(os.path.join(K, pkg, 'player', f)), f; refs[pkg].append(m['ref']); continue
    P = os.path.join(W, 'player', f); local.append(f)
    assert 'native' in m and sha(P) == m['sha256'] == sha(os.path.join(ROOT, m['native'])) and m['sha256'] in ISHA, f
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read(); found = set(re.findall(r'(?:\.\./staging-main36[34]/)?player/[\w\-]+\.png', html))
want = set(refs['staging-main363']) | set(refs['staging-main364']) | {'player/' + f for f in local}
assert found == want and set(local) == set(os.listdir(os.path.join(W, 'player'))), found ^ want
for d_ in ('data', 'player', 'source-main366'): os.makedirs(os.path.join(OUT, d_))
for f in ('session-states.json', 'r6.json', 'html-check.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'r6-check.json'), os.path.join(OUT, 'data', 'r6-check.json')); shutil.copy2(os.path.join(W, 'shots', 'r6-shots.json'), os.path.join(OUT, 'data', 'r6-shots.json'))
for f in local: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main366', f))
BOARD = 'm366-01-派人档上手.png'
for f in ('session.html', 'r6-fields.md', 'crew-entry-map.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequests': sha(AR), 'artRequestsHeads': heads[:2], 'copyRules': sha(RULES), 'receipt366': RECEIPT366, 'index': X['index'],
           'frames': {'native364New': sorted(local), 'byPath363': len(refs['staging-main363']), 'byPath364': len(refs['staging-main364'])}, 'notCaptured': X['notCaptured'],
           'entry': 'session.html', 'map': 'crew-entry-map.md', 'chapters': D['chapters'], 'textCards': [k for k, v in D['states'].items() if v.get('kind') == 'text'],
           'frozenVerified': FROZEN, 'checks': {'frames': rc['checks'], 'session': hc['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN366 · 派人档上手会话（候选）\n\n'
    '- `crew-entry-map.md`：招聘与职责入口、船员页与推进抢修的命令 / 字段映射、两套授权对照、接口缺口。\n'
    '- `session.html`：派人档从受损起接成整趟运输（返港 → 补给 → 雇佣与职责 → 派工 / 接手 → 续运 → 交付结算）；主线不变。须与 `staging-main363`、`staging-main364` 放在同一目录（%d + %d 个画面按路径引用，SHA 已核对）。\n'
    '- `player/`：%d 张新增 MAIN364 原图（派人档 受损 → 船坞，路径与 SHA 见 `data/r6.json`）。补给、雇佣、在岗页本档未拍，为示意卡。\n'
    '- `r6-fields.md`：依据、画面来源、未完成项、开发日志。\n'
    '- `%s`：对照板。\n'
    '- `data/`：会话数据；画面检查 %d 项、会话检查 %d 项、浏览器检查 %d 项，全过。\n'
    '- `source-main366/`：可复现脚本。\n' % (len(refs['staging-main363']), len(refs['staging-main364']), len(local), BOARD, rc['checks'], hc['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; frames', len(local), 'new +', len(refs['staging-main363']), '+', len(refs['staging-main364']), 'by path; SHA256SUMS',
      sha(os.path.join(OUT, 'SHA256SUMS.txt')))
