# ART-UI-11 MAIN347 (Claude): freezes work-main347 into staging-main347 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN347, the copy rules file is present, every build / shot check passed, the sample references only shipped images.
# Usage: python qm_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main347'), os.path.join(K, 'work-main347'), os.path.join(K, 'staging-main347')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN347'), ('ArtRequests top is not MAIN347', top)
assert os.path.exists(RULES)
chk = json.load(open(os.path.join(W, 'qm-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-qm', 'qm-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main347 exists (frozen)'
html = open(os.path.join(W, 'next-business-sample.html'), encoding='utf-8').read()
refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert refs == ['player/' + f for f in PLAYER], (refs, PLAYER)
os.makedirs(os.path.join(OUT, 'player')); os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source-main347'))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('next-business.json', 'next-business-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'qm-check.json'), os.path.join(OUT, 'data', 'qm-check.json')); shutil.copy2(os.path.join(W, 'shots-qm', 'qm-shots.json'), os.path.join(OUT, 'data', 'qm-shots.json'))
for f in ('qm_build.py', 'qm_html.py', 'qm.template.html', 'qm_shots.js', 'qm_sheets.py', 'qm_package.py', 'fitkit.py', 'yr_build.py', 'wb_badge.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main347', f))
for f in ('next-business-sample.html', 'next-business-fields.md', 'm347-01-启明卸矿与下一笔生意.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'next-business.json'), encoding='utf-8'))
inputs = {'artRequestsTop': top, 'artRequests': {'path': 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'sha256': sha(AR)},
          'copyRules': {'path': 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md', 'sha256': sha(RULES)},
          'bases': B['bases'], 'layoutReferences': B['references'],
          'fixture': 'Starship-Unreal-Lab/Builds/Wayfarer-Playable-346/Windows/WayfarerCandidate/Automation/Verification/save_package_a4d5e1a3aeab425ba0ec0d818a061780/settled-mine.json',
          'referencedCaptures': 'next-business-fields.md §一 / §二 (paths and SHA-256)', 'checks': {'build': chk['checks'], 'shots': shots['checks']}}
json.dump(inputs, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN347 · 启明港卸矿与下一笔生意\n\n'
    '- `player/`：无标注新画面 × 720p / 1080p：`qm-ledger`（BR-002 结算后账本，金额留空）、`qm-factory-none`（自营矿料 0 U，原因 + 买入矿料）、'
    '`qm-trade-buy`（买入矿料 4 U，应付与余额留空）、`qm-factory-quote`（自营矿料 4 U，加工费 80 CR）。\n'
    '- `next-business-sample.html`：可点样板（`?r=720|1080`）。`next-business-fields.md`：石脊实拍引用（路径与 SHA）、MAIN344 留白补齐、字段来源、提案口径与待测项。\n'
    '- `m347-01-启明卸矿与下一笔生意.png`：对照板。`data/`：出帧与截图检查（%d + %d 项全过）。`source-main347/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
