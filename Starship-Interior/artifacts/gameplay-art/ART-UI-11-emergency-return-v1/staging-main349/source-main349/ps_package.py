# ART-UI-11 MAIN349 (Claude): freezes work-main349 into staging-main349 (refuses to overwrite). Checks first: the ArtRequests top section is MAIN349,
# the copy rules file is present, the E349-01 repair and the earlier packages are unchanged, every build / shot check passed, the sample references
# only shipped images. Usage: python ps_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main349'), os.path.join(K, 'work-main349'), os.path.join(K, 'staging-main349')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN349'), top
assert os.path.exists(RULES)
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
chk = json.load(open(os.path.join(W, 'ps-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-ps', 'ps-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main349 exists (frozen)'
html = open(os.path.join(W, 'partial-sale-sample.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png')); assert refs == ['player/' + f for f in PLAYER], (refs, PLAYER)
os.makedirs(os.path.join(OUT, 'player')); os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source-main349'))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('partial-sale.json', 'partial-sale-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'ps-check.json'), os.path.join(OUT, 'data', 'ps-check.json')); shutil.copy2(os.path.join(W, 'shots-ps', 'ps-shots.json'), os.path.join(OUT, 'data', 'ps-shots.json'))
for f in ('ps_build.py', 'ps_html.py', 'ps.template.html', 'ps_shots.js', 'ps_sheets.py', 'ps_package.py', 'fitkit.py', 'yr_build.py', 'wb_badge.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main349', f))
for f in ('partial-sale-sample.html', 'partial-sale-fields.md', 'm349-01-先卖一部分配件.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'partial-sale.json'), encoding='utf-8'))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-parts-flow-main349-review.json',
           'measured349': B['measured349'], 'captures': B['captures'], 'repairE349_01': {'path': 'staging-main348r2', 'sha256sums': FROZEN['staging-main348r2']},
           'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'shots': shots['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN349 · 先卖一部分配件\n\n'
    '- `player/`：需要决定的无标注帧 × 720p / 1080p：`ps-quote`（卖 1 U：应收留空、分摊成本 202、剩余持货成本 606）、`ps-sold`（成交后：持货 3 U、剩余持货成本 606、余货异港预估留空）。\n'
    '- `partial-sale-sample.html`：可点样板（成交只提交一次）。`partial-sale-fields.md`：E349-01 修正（staging-main348r2）、数据出处、提案与待测项。\n'
    '- `m349-01-先卖一部分配件.png`：对照板。`data/`：出帧 %d 项、截图 %d 项全过。`source-main349/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
