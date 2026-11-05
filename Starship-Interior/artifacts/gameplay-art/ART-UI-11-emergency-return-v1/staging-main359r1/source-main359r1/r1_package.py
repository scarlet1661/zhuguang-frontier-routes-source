# ART-UI-11 MAIN359 r1 (Claude): freezes work-main359r1 into staging-main359r1 (refuses to overwrite). The package ships the session entry, the
# BR-004 frames and data; every other frame is a file of the frozen staging-main359 package referenced by path (../staging-main359/player/...).
# Checks first: ArtRequests / receipt (r1_asks.py), copy rules, every earlier package unchanged, all checks passed, the BR-004 bases are the
# 359 byte copies, every reused reference resolves to a 359 file whose SHA matches its SHA256SUMS, and session.html references exactly these.
# Usage: python r1_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main359r1'), os.path.join(K, 'work-main359r1'), os.path.join(K, 'staging-main359r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab')
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); RULES = os.path.join(UL, 'Docs', '文案评审', '玩家界面文案必读.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
exec(open(os.path.join(SRC, 'r1_asks.py'), encoding='utf-8').read())
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468', 'staging-main354r1': 'a4c91fd71f0712de1b03d985d271edfa8bb272bf09c7f4baeee825e0512b963e',
          'staging-main355': 'de026697d07ddc0d6326c19f427f9547f2b5ddc5cfb1ed02e8c7b28ed3a4f473', 'staging-main356': 'e4d2d343f68bb14ae2e35d9f4ef655ef5e449455bb7318a93511772d4c723f24',
          'staging-main356r1': '5c6484ba597a22b7092f379caab88e0dbeefb39e4f6be9a7d142798250926c68', 'staging-main357': 'e421851619dad32b7028809e7c988588dece2415b3a6180517e42c2c2ec7871b',
          'staging-main357r1': 'fe61b3a702d0df2af14f84c64e8fdc15ecc4b0e3fc7ef4d5f3dc1f244f97c3e1', 'staging-main357r2': '1f4b09dd5e443d6ba154d3d6d9da7d9ed3e5272a83ff62d693cb6d030d438cdd',
          'staging-main359': 'c1b645cc6c5202f7f840404b7ee2846b56fe8a859b465e30a182add29b89c825'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
SUMS9 = {l[66:]: l[:64] for l in open(os.path.join(K, 'staging-main359', 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
chk = json.load(open(os.path.join(W, 'b4-check.json'), encoding='utf-8')); sh = json.load(open(os.path.join(W, 'shots', 'ss-shots.json'), encoding='utf-8'))
assert chk['passed'] and sh['passed'] and not sh['pageErrors'], 'checks failed'
FLOWS = ('session', 'split', 'acceptFailed', 'retryDouble', 'f2path', 'chapters', 'doubleClick', 'keyboard')
assert all(sh['run'].get('%s:%s' % (k, t)) for k in FLOWS for t in ('720', '1080')) and sh['run'].get('money:oneTable'), 'flows not run'
B4 = json.load(open(os.path.join(W, 'data', 'b4.json'), encoding='utf-8'))
for k, v in B4['bases'].items(): assert sha(os.path.join(K, v['path'])) == v['sha256'] == SUMS9[v['path'].split('/', 1)[1]], k
assert not os.path.exists(OUT), 'staging-main359r1 exists (frozen)'
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
REFS = sorted({p for v in D['img'].values() for p in v.values()})
LOCAL = [p.split('/', 1)[1] for p in REFS if p.startswith('player/')]; REUSED = [p for p in REFS if p.startswith('../staging-main359/player/')]
assert len(LOCAL) + len(REUSED) == len(REFS), 'unexpected image path'
assert sorted(LOCAL) == sorted(B4['images']), (LOCAL, list(B4['images']))
for p in REUSED: rel = p[len('../staging-main359/'):]; assert sha(os.path.join(K, 'staging-main359', rel)) == SUMS9[rel], p
html = open(os.path.join(W, 'session.html'), encoding='utf-8').read(); refs = set(re.findall(r'(?:\.\./staging-main359/)?player/[\w\-]+\.png', html))
assert refs == set(REFS), refs ^ set(REFS)
for d_ in ('player', 'data', 'source-main359r1'): os.makedirs(os.path.join(OUT, d_))
for f in LOCAL: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('session-states.json', 'b4.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'b4-check.json'), os.path.join(OUT, 'data', 'b4-check.json')); shutil.copy2(os.path.join(W, 'shots', 'ss-shots.json'), os.path.join(OUT, 'data', 'ss-shots.json'))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.js', '.html')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main359r1', f))
BOARD = 'm359r1-01-BR004到启明港.png'
for f in ('session.html', 'session-fields.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
json.dump({'artRequests': sha(AR), 'artRequestsHeads': heads[:3], 'copyRules': sha(RULES), 'receipt359': RECEIPT359,
           'reuses': {'package': 'staging-main359', 'sha256sums': FROZEN['staging-main359'], 'frames': len(REUSED), 'note': 'referenced by path, SHA checked against its SHA256SUMS'},
           'entry': 'session.html', 'chapters': D['chapters'], 'newFrames': LOCAL, 'textCards': [k for k, v in D['states'].items() if v.get('kind') == 'text'],
           'blank': ['BR-004 实收（通知 +____ CR）', '最近结算：委托净收 / 售货损益 / 维修支出 / 已实现 / 期间净变动 / 当前余额 / 当前在船成本', '到港后余额', '流水与 BR-004 结算单'],
           'waitingOriginals': ['BR-004 启明港到港（驾驶仪 货舱 12 / 24 U · 交付并卸货）', 'BR-004 卸货中（还要卸 12 U · 2 个货位）', 'BR-004 作业页已归位（已入库 12 U）',
                                'BR-004 船坞与最近结算账本（替换本包两张留空帧）', '远望站清仓后作业页已归位（s8-done）'],
           'frozenVerified': FROZEN, 'checks': {'b4': chk['checks'], 'browser': sh['checks']}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN359 r1 · BR-004 到启明港：交付 → 卸货 → 归位 → 账本（候选）\n\n'
    '- `session.html`：staging-main359 的连续会话加第六章「BR-004 到启明港」；顶栏章节可直接跳到这一段，也可从远望站启航后按「下一时刻」接上。须与 `staging-main359` 放在同一目录下（已有画面按路径引用）。\n'
    '- `player/`：本包新增 %d 张（BR-004 船坞、最近结算账本，720p / 1080p，金额留空）；其余 %d 个引用都是 staging-main359 的文件，SHA 已核对。\n'
    '- `session-fields.md`：依据、BR-004 这一段的画面与留空、待补原图与开发日志。\n'
    '- `%s`：对照板。\n'
    '- `data/`：BR-004 出帧 %d 项，浏览器 %d 项，全过。\n'
    '- `source-main359r1/`：可复现脚本。\n' % (len(LOCAL), len(REUSED), BOARD, chk['checks'], sh['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; new frames', len(LOCAL), 'reused', len(REUSED), '; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
