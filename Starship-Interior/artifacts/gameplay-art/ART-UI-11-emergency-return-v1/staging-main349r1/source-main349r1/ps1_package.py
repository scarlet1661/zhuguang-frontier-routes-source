# ART-UI-11 MAIN349 r1 (Claude): freezes work-main349r1 into staging-main349r1 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN349, the copy rules file is present, every earlier package is unchanged, every build / shot check and the E349-01 re-check passed (ops stay 1
# in Codex's probe), the sample references only shipped images. Usage: python ps1_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main349r1'), os.path.join(K, 'work-main349r1'), os.path.join(K, 'staging-main349r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN350'), top                     # MAIN350: E349-01 closed, E350-01 = this package's ps-sold amount row
assert os.path.exists(RULES)
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
chk = json.load(open(os.path.join(W, 'ps1-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-ps', 'ps-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
RC = os.path.join(W, 'recheck-348r2'); rs = json.load(open(os.path.join(RC, 'shots', 'pf-shots.json'), encoding='utf-8')); probe = json.load(open(os.path.join(RC, 'probe-committed-result.json'), encoding='utf-8'))
assert rs['passed'] and not rs['pageErrors'], 'E349-01 re-check failed'
assert len(probe) == 4 and all(st['ops'] == 1 for g in probe for st in g['states']), 'probe ops'
assert not os.path.exists(OUT), 'staging-main349r1 exists (frozen)'
html = open(os.path.join(W, 'partial-sale-sample.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png')); assert refs == ['player/' + f for f in PLAYER], (refs, PLAYER)
for d_ in ('player', 'data', os.path.join('data', 'e349-recheck'), 'source-main349r1'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('partial-sale-r1.json', 'partial-sale-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'ps1-check.json'), os.path.join(OUT, 'data', 'ps1-check.json')); shutil.copy2(os.path.join(W, 'shots-ps', 'ps-shots.json'), os.path.join(OUT, 'data', 'ps-shots.json'))
shutil.copy2(os.path.join(RC, 'shots', 'pf-shots.json'), os.path.join(OUT, 'data', 'e349-recheck', 'pf-shots.json'))
shutil.copy2(os.path.join(RC, 'probe-committed-result.json'), os.path.join(OUT, 'data', 'e349-recheck', 'probe-committed-result.json'))
for f in ('ps1_build.py', 'ps1_html.py', 'ps1.template.html', 'ps1_shots.js', 'ps1_sheets.py', 'ps1_package.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main349r1', f))
for f in ('partial-sale-sample.html', 'partial-sale-fields.md', 'm349r1-01-先卖一部分配件.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'partial-sale-r1.json'), encoding='utf-8'))
PR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Parts349', 'probe-committed.js')
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-parts-flow-main349-review.json',
           'reviewSha256': sha(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-parts-flow-main349-review.json')),
           'review350': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-partial-main350-review.json',
           'review350Sha256': sha(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-partial-main350-review.json')),
           'fixes': {'E350-01': 'ps-sold 数量行 = 余下 3 U = 卖出打开的报价（ps-rest）；取消报价后仍只有 1 U 一笔成交'},
           'shippingExe': B['measured349']['exe'], 'measured349': B['measured349'], 'measured350': B['measured350'], 'captures': B['captures'],
           'repairE349_01': {'path': 'staging-main348r2', 'sha256sums': FROZEN['staging-main348r2'], 'recheckChecks': rs['checks'],
                             'probe': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Parts349/probe-committed.js', 'sha256': sha(PR)}},
           'supersedes': {'path': 'staging-main349', 'sha256sums': FROZEN['staging-main349'], 'why': 'r2 实拍底板：舷窗外标牌、领取通知、成交页无通知、回执比较表写法'},
           'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'shots': shots['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN349 r1 / E350-01 · 先卖一部分配件（r2 实拍底板，MAIN350 实测金额）\n\n'
    '- `player/`：需要决定的无标注帧，720p / 1080p 各 3 张：\n'
    '  - `ps-quote`：卖 1 U 的报价。应收 54，分摊成本 202，剩余持货成本 606，亏损 −148。\n'
    '  - `ps-sold`：搬运结束后的成交页。实收 54，持货 3 U，剩余持货成本 606；数量行 3 U（E350-01）；启明 156 / 远望约 264 / 麦穗约 352。\n'
    '  - `ps-rest`：卖出余下 3 U 的报价。应收 156，本批成本 606，亏损 −450。\n'
    '- `partial-sale-sample.html`：可点样板，两笔成交各提交一次。\n'
    '- `partial-sale-fields.md`：E349-01 复验、E350-01、数据出处、待测项和开发日志。\n'
    '- `m349r1-01-先卖一部分配件.png`：对照板。\n'
    '- `data/`：出帧 %d 项、浏览器 %d 项全过；`e349-recheck/` 为 staging-main348r2 的两档复验（%d 项）和回执脚本结果。\n'
    '- `source-main349r1/`：可复现脚本。\n' % (chk['checks'], shots['checks'], rs['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
