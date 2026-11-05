# ART-UI-11 MAIN350 (Claude): freezes work-main350 into staging-main350 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN350, the copy rules file is present, every earlier package is unchanged (incl. staging-main349r1, whose ps-sold this sample reuses by
# path), all checks passed, the sample references only shipped images or staging-main349r1 ps-sold. Usage: python ra_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main350'), os.path.join(K, 'work-main350'), os.path.join(K, 'staging-main350')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN351'), top                     # MAIN351 (20:15): E350-01 closed; 远望站 measured 264 / 3873
assert os.path.exists(RULES)
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf'}
sums = {}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l); sums[(pkg, l[66:])] = l[:64]
chk = json.load(open(os.path.join(W, 'ra-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-ra', 'ra-shots.json'), encoding='utf-8'))
rec = json.load(open(os.path.join(W, 'data', 'e350-recheck.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'] and rec['passed'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main350 exists (frozen)'
html = open(os.path.join(W, 'relay-sample.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'(?:\.\./staging-main349r1/)?player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
own = [x for x in refs if not x.startswith('../')]; reuse = [x for x in refs if x.startswith('../')]
assert own == ['player/' + f for f in PLAYER], (own, PLAYER)
assert reuse == ['../staging-main349r1/player/ps-sold-1080.png', '../staging-main349r1/player/ps-sold-720.png'], reuse
REUSE = {x: sums[('staging-main349r1', x[len('../staging-main349r1/'):])] for x in reuse}
for d_ in ('player', 'data', 'source-main350'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('relay-arrival.json', 'relay-states.json', 'e350-recheck.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'ra-check.json'), os.path.join(OUT, 'data', 'ra-check.json')); shutil.copy2(os.path.join(W, 'shots-ra', 'ra-shots.json'), os.path.join(OUT, 'data', 'ra-shots.json'))
for f in ('ra_build.py', 'ra_html.py', 'ra.template.html', 'ra_shots.js', 'e350_recheck.js', 'ra_sheets.py', 'ra_package.py', 'ps1_build.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main350', f))
for f in ('relay-sample.html', 'relay-fields.md', 'm350-01-带余货去异港.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'relay-arrival.json'), encoding='utf-8'))
REV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-partial-main350-review.json')
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review350': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-partial-main350-review.json',
           'review350Sha256': sha(REV), 'review351': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-partial-r1-main351-review.json',
           'review351Sha256': sha(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-partial-r1-main351-review.json')), 'measured': B['measured'], 'captures': B['captures'], 'reusedFrames': REUSE,
           'e350_01': {'fixedIn': {'path': 'staging-main349r1', 'sha256sums': FROZEN['staging-main349r1'], 'commit': '5144afdf'}, 'recheck': {'checks': rec['checks'], 'passed': rec['passed']},
                       'againstShipping': B['e350']},
           'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'shots': shots['checks'], 'e350Recheck': rec['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN350 / MAIN351 · E350-01 复验 + 启明先卖 1 U、带余下 3 U 直达远望站\n\n'
    '- `relay-sample.html`：可点样板。启明港离港前（复用 `../staging-main349r1/player/ps-sold-*`）→ 离港 → 远望站到港 → 卖出 3 U 或取消持有。\n'
    '- `player/`：远望站无标注帧，720p / 1080p 各 3 张（MAIN351 实测金额）：\n'
    '  - `rv-arrive`：到港，也是取消报价后的页。本港报价 264 / −342，成本 606 只在表末，余额 3609；从远望出发的两港预估待测留空。\n'
    '  - `rv-quote`：卖出 3 U 的报价。应收 264，本批成本 606，亏损 −342。\n'
    '  - `rv-sold`：成交后。实收 264，持货 0 U，余额 3873。\n'
    '- `relay-fields.md`：E350-01 复验与实拍对照、数据出处、底板来源、待测项和开发日志。\n'
    '- `m350-01-带余货去异港.png`：对照板。\n'
    '- `data/`：出帧 %d 项、浏览器 %d 项、E350-01 复验 %d 项全过。\n'
    '- `source-main350/`：可复现脚本。\n' % (chk['checks'], shots['checks'], rec['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
