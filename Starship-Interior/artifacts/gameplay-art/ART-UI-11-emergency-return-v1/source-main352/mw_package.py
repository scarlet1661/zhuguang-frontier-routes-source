# ART-UI-11 MAIN352 (Claude): freezes work-main352 into staging-main352 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN352, the copy rules file is present, every earlier package is unchanged, all checks passed, the six 远望站 frames are byte-identical to
# the receipt's native captures, the sample references only shipped images. Usage: python mw_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main352'), os.path.join(K, 'work-main352'), os.path.join(K, 'staging-main352')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN352'), top
assert os.path.exists(RULES)
FROZEN = {'staging-main348': 'f338567d68226ed9ae43d2bcc99264c197724cca0ed84828dbd3d917040fc449', 'staging-main348r1': 'cac9c2532833281500c29f96566296082a8bd0675920c7d9c7c0c96455755767',
          'staging-main348r2': '4f95c068ed8d77bb51386d81e0a9a4dc6afd31637e1143935c5059c0560b4b0a', 'staging-main349': 'addbf370271242089311714d1c5b31b1104fcc9b9a1c922104d820d97c4faa8c',
          'staging-main349r1': 'a42f0fed8c62d905fb08d83b7577d7152abab4888937833953040f5a38aeedaf', 'staging-main350': '8239cbb37ca419962124201a1ee61482e2c250aad2e7dea37158d226e622e2d2'}
for pkg, want in FROZEN.items():
    P = os.path.join(K, pkg); assert sha(os.path.join(P, 'SHA256SUMS.txt')) == want, pkg
    for l in open(os.path.join(P, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P, l[66:])) == l[:64], (pkg, l)
chk = json.load(open(os.path.join(W, 'mw-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-mw', 'mw-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-relay-main352-review.json'); REV = json.load(open(REVP, encoding='utf-8'))
NATIVE = {}
for t in ('720', '1080'):
    for k in ('rv-arrive', 'rv-quote', 'rv-sold'):
        h = sha(os.path.join(W, 'player', '%s-%s.png' % (k, t))); assert h == REV['captures'][t]['Automation/Evidence/Relay352/shipping/%s/%s.png' % (t, k)], (k, t); NATIVE['player/%s-%s.png' % (k, t)] = h
assert not os.path.exists(OUT), 'staging-main352 exists (frozen)'
html = open(os.path.join(W, 'meadow-sample.html'), encoding='utf-8').read(); refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png')); assert refs == ['player/' + f for f in PLAYER], (refs, PLAYER)
for d_ in ('player', 'data', 'source-main352'): os.makedirs(os.path.join(OUT, d_))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('meadow-arrival.json', 'meadow-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'mw-check.json'), os.path.join(OUT, 'data', 'mw-check.json')); shutil.copy2(os.path.join(W, 'shots-mw', 'mw-shots.json'), os.path.join(OUT, 'data', 'mw-shots.json'))
for f in ('mw_build.py', 'mw_html.py', 'mw.template.html', 'mw_shots.js', 'mw_sheets.py', 'mw_package.py', 'ps1_build.py', 'fitkit.py', 'yr_build.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main352', f))
for f in ('meadow-sample.html', 'meadow-fields.md', 'm352-01-带余货去麦穗.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'meadow-arrival.json'), encoding='utf-8'))
json.dump({'artRequestsTop': top, 'artRequests': sha(AR), 'copyRules': sha(RULES), 'review352': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-relay-main352-review.json',
           'review352Sha256': sha(REVP), 'measured': B['measured'], 'captures': B['captures'], 'nativeFrames': NATIVE,
           'replaces': {'path': 'staging-main350', 'sha256sums': FROZEN['staging-main350'], 'frames': ['rv-arrive', 'rv-quote', 'rv-sold'], 'why': '远望站原生截图（目的地显示为远望站，预估已填）'},
           'sign': B['sign'], 'frozenVerified': FROZEN, 'checks': {'build': chk['checks'], 'shots': shots['checks']}}, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN352 · 远望站原生画面 + 远望取消出售、带 3 U 去麦穗站\n\n'
    '- `meadow-sample.html`：可点样板。远望站报价 → 取消 → 离港（出港预估麦穗约 352）→ 麦穗站到港 → 卖出或继续持有；另有远望卖出分支。\n'
    '- `player/`，720p / 1080p 各一套：\n'
    '  - `rv-arrive` / `rv-quote` / `rv-sold`：Codex 远望站原生截图，SHA 与回执一致，替换 staging-main350 的拼合版。比较表含启明约 156、麦穗约 352。\n'
    '  - `mw-arrive` / `mw-quote` / `mw-sold`：麦穗站新增决策帧，在同状态原生截图上改字。麦穗站报价、实收和成交后余额留空；到港和报价时余额 3609。\n'
    '- `meadow-fields.md`：数据出处、改字方法、待测项和开发日志。\n'
    '- `m352-01-带余货去麦穗.png`：对照板。\n'
    '- `data/`：出帧 %d 项、浏览器 %d 项全过。\n'
    '- `source-main352/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
