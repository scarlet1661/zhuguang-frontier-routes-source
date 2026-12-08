# ART-UI-11 MAIN353 (Claude): freezes work-main353 into staging-main353 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN353, the copy rules file is present, every earlier package is unchanged, all checks passed, the eight native frames match the MAIN353
# receipt, the entry references only shipped images or staging-main352's rv-* by path. Usage: python lg_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main353'), os.path.join(K, 'work-main353'), os.path.join(K, 'staging-main353')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN353'), top
assert os.path.exists(RULES)
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2',
          'staging-main352': 'effa30d5eef871c319e8c0db0781059ce1ea3c3fd744b755be663fa95a7c3235'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'lg-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-lg', 'lg-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-meadow-main353-review.json'); REV = json.load(open(REVP, encoding='utf-8'))
NATIVE = {}
for t in ('720', '1080'):
    for k, nm in (('md-arrive', 'mw-arrive'), ('md-quote', 'mw-quote'), ('md-sold', 'mw-sold'), ('md-ledger', 'lg-m')):
        h = sha(os.path.join(W, 'player', '%s-%s.png' % (nm, t))); assert h == REV['screens']['%s/%s.png' % (t, k)]['sha256'], (nm, t); NATIVE['player/%s-%s.png' % (nm, t)] = h
assert not os.path.exists(OUT), 'staging-main353 exists (frozen)'
html = open(os.path.join(W, 'ledger-review.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main352/)?player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
own = [x for x in refs if not x.startswith('../')]; reuse = [x for x in refs if x.startswith('../')]
assert own == ['player/' + f for f in PLAYER], (own, PLAYER)
assert reuse == sorted('../staging-main352/player/%s-%s.png' % (k, t) for k in ('rv-arrive', 'rv-quote', 'rv-sold') for t in ('1080', '720')), reuse
REUSE = {x: sums[('staging-main352', x[len('../staging-main352/'):])] for x in reuse}
for d_ in ('player', 'data', 'source-main353'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('ledger-review.json', 'ledger-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'lg-check.json'), os.path.join(OUT, 'data', 'lg-check.json')); shutil.copy2(os.path.join(W, 'shots-lg', 'lg-shots.json'), os.path.join(OUT, 'data', 'lg-shots.json'))
for f in ('lg_build.py', 'lg_html.py', 'lg.template.html', 'lg_shots.js', 'lg_sheets.py', 'lg_package.py', 'ps1_build.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main353', f))
for f in ('ledger-review.html', 'ledger-fields.md', 'm353-01-清仓账本复盘.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'ledger-review.json'), encoding='utf-8'))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review353': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-meadow-main353-review.json',
           'review353Sha256': sha(REVP), 'captures': B['captures'], 'ledger': B['ledger'], 'nativeFrames': NATIVE, 'reusedFrames': REUSE,
           'fixes': {'E353-01': 'mw-arrive / mw-quote / mw-sold = Meadow353 原生截图（当前港麦穗，背后驾驶仪远望站 · 下一程）'},
           'proposals': ['历史流水卖出行加「损益 ±N CR」', '领取行加「成本 808 CR」', '点售货损益行展开历史流水'],
           'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'shots': shots['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN353 · E353-01 + 首趟委托加工到最终清仓的 F2 账本复盘（候选）\n\n'
    '- `ledger-review.html`：可点入口。麦穗卖出 / 远望卖出两条结局分开，各有到港 → 报价 → 成交 → 账本 → 展开历史流水；远望三帧按路径复用 `../staging-main352/player/rv-*`。\n'
    '- `player/`，720p / 1080p 各一套：\n'
    '  - `mw-arrive` / `mw-quote` / `mw-sold`：Meadow353 原生截图，E353-01 替换改字帧。\n'
    '  - `lg-m`：原生 md-ledger，麦穗结局默认账本。\n'
    '  - `lg-m-hist`：麦穗结局展开历史流水。\n'
    '  - `lg-r` / `lg-r-hist`：远望结局账本及展开流水。\n'
    '- `ledger-fields.md`：数据出处、加工费只计一次的算法、两结局对照、提案、待确认项和开发日志。\n'
    '- `m353-01-清仓账本复盘.png`：对照板。\n'
    '- `data/`：出帧 %d 项、浏览器 %d 项全过。\n'
    '- `source-main353/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
