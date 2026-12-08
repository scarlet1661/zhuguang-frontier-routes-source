# ART-UI-11 MAIN354 r1 (Claude): freezes work-main354r1 into staging-main354r1 (refuses to overwrite). Checks first: the ArtRequests top section
# is MAIN354, the copy rules are unchanged, every earlier package is unchanged, all checks passed, nx-orders-a equals the frozen staging-main354
# frame (so it is not shipped again), the entry references only shipped images or staging-main353 lg-m / staging-main354 nx-orders by path.
# Usage: python ns_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main354r1'), os.path.join(K, 'work-main354r1'), os.path.join(K, 'staging-main354r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-ledger-main354-review.json')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN354'), top
assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235', 'staging-main353': 'b17360a7d1d37e15f61f59831f18f7a538bc8a8e37262a724007a00499171e88',
          'staging-main354': '09ab4dab8b4bb1f3fcbc5af8c2894595dd2da7a24df9d61a4296da1cdbd6c468'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'ns-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-ns', 'ns-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
for t in ('720', '1080'): assert sha(os.path.join(W, 'player', 'nx-orders-a-%s.png' % t)) == sums[('staging-main354', 'player/nx-orders-%s.png' % t)], t
assert not os.path.exists(OUT), 'staging-main354r1 exists (frozen)'
html = open(os.path.join(W, 'next-order.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main35[34]/)?player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png') and not f.startswith('nx-orders-a-'))
own = [x for x in refs if not x.startswith('../')]; reuse = [x for x in refs if x.startswith('../')]
assert own == ['player/' + f for f in PLAYER], (own, PLAYER)
assert reuse == sorted(['../staging-main353/player/lg-m-%s.png' % t for t in ('1080', '720')] + ['../staging-main354/player/nx-orders-%s.png' % t for t in ('1080', '720')]), reuse
REUSE = {x: sums[(x.split('/')[1], x.split('/', 2)[2])] for x in reuse}
FIX = {t: 'Starship-Unreal-Lab/Automation/Evidence/Meadow353/shipping/%s/post-sale-test-fixture.json' % t for t in ('720', '1080')}
for d_ in ('player', 'data', 'source-main354r1'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('next-order-r1.json', 'next-order-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'ns-check.json'), os.path.join(OUT, 'data', 'ns-check.json')); shutil.copy2(os.path.join(W, 'shots-ns', 'ns-shots.json'), os.path.join(OUT, 'data', 'ns-shots.json'))
for f in ('ns_build.py', 'ns_html.py', 'ns.template.html', 'ns_shots.js', 'ns_sheets.py', 'ns_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main354r1', f))
for f in ('next-order.html', 'next-order-fields.md', 'm354r1-01-接下一单.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'next-order-r1.json'), encoding='utf-8'))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review354': os.path.relpath(REVP, ROOT).replace('\\', '/'), 'review354Sha256': sha(REVP),
           'captures': B['captures'], 'startState': {'fixture': FIX, 'fixtureSha256': {t: sha(os.path.join(ROOT, p)) for t, p in FIX.items()}, 'stage': 'available', 'dock': 'meadow',
           'credits': 3961, 'hold': '0 / 24 U'},
           'compare': {'meadow_return': {'destination': '启明港（目录固定 haven）', 'cold': False, 'catalogUnits': 8},
                       'relief': {'destination': '留空：随当前航线目的地，实拍驾驶仪（远望站）与测试档（麦穗 → 启明港）不一致', 'cold': False, 'catalogUnits': 12}},
           'blank': ['货量', '等级标记', '航线风险', '风险说明行', '报酬', '服务费', '净收入上限', '列表货量 / 上限', '边境补给去向', '还要装', '装后货位与在船'],
           'reusedFrames': REUSE, 'ledgerReplacement': 'MAIN354 队列 41–44 原图到后，新目录按 SHA 替换 lg-m', 'frozenVerified': FROZEN,
           'checks': {'build': chk['checks'], 'shots': shots['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN354 r1 · 麦穗清仓后接下一单：比较 → 接取 → 装货 → 启航（候选）\n\n'
    '- `next-order.html`：可点入口。账本 → 委托（比较合作社收成回运 / 边境补给）→ 接取委托 → 本趟委托 · 一键装货 → 作业 · 装货中 → 已归位 · 启航。\n'
    '  - 账本按路径复用 `../staging-main353/player/lg-m-*`。\n'
    '  - 合作社收成回运那张委托页按路径复用 `../staging-main354/player/nx-orders-*`（本次重建逐字节一致）。\n'
    '- `player/`，720p / 1080p 各一套，无标注：`nx-orders-b`、`nx-taken-a`、`nx-taken-b`、`nx-loading`、`nx-ready`。\n'
    '- `next-order-fields.md`：每步的决定、两单对照、数据出处、待实拍清单和开发日志。\n'
    '- `m354r1-01-接下一单.png`：对照板。\n'
    '- `data/`：出帧 %d 项、浏览器 %d 项全过。\n'
    '- `source-main354r1/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
