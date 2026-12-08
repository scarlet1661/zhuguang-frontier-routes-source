# ART-UI-11 MAIN348 (Claude): freezes work-main348 into staging-main348 (refuses to overwrite). Checks first: the ArtRequests top section is
# MAIN348, the copy rules file is present, staging-main347 is unchanged, every build / shot check passed, the sample references only shipped images.
# Usage: python pf_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, re
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, 'source-main348'), os.path.join(K, 'work-main348'), os.path.join(K, 'staging-main348')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); RULES = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', '文案评审', '玩家界面文案必读.md')
top = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith('## MAIN348'), ('ArtRequests top is not MAIN348', top)
assert os.path.exists(RULES)
P347 = os.path.join(K, 'staging-main347')
assert sha(os.path.join(P347, 'SHA256SUMS.txt')) == '277017c99866d85b611d02af172a46ffd4eff8b93569d571348df33c41940195'
for l in open(os.path.join(P347, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(P347, l[66:])) == l[:64], l
R1 = os.path.join(K, 'staging-main347r1'); R1SUMS = sha(os.path.join(R1, 'SHA256SUMS.txt'))                  # the E348-01 repair, frozen first
assert R1SUMS == '20b70869358b95e878add382c68d9b05429297967be3b491c1edd759e47353e5'
for l in open(os.path.join(R1, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines(): assert sha(os.path.join(R1, l[66:])) == l[:64], l
chk = json.load(open(os.path.join(W, 'pf-check.json'), encoding='utf-8')); shots = json.load(open(os.path.join(W, 'shots-pf', 'pf-shots.json'), encoding='utf-8'))
assert chk['passed'] and shots['passed'] and not shots['pageErrors'], 'checks failed'
assert not os.path.exists(OUT), 'staging-main348 exists (frozen)'
html = open(os.path.join(W, 'parts-flow-sample.html'), encoding='utf-8').read()
refs = sorted(set(re.findall(r'player/[\w\-]+\.png', html)))
PLAYER = sorted(f for f in os.listdir(os.path.join(W, 'player')) if f.endswith('.png'))
assert refs == ['player/' + f for f in PLAYER], (refs, PLAYER)
os.makedirs(os.path.join(OUT, 'player')); os.makedirs(os.path.join(OUT, 'data')); os.makedirs(os.path.join(OUT, 'source-main348'))
for f in PLAYER: shutil.copy2(os.path.join(W, 'player', f), os.path.join(OUT, 'player', f))
for f in ('parts-flow.json', 'parts-flow-states.json'): shutil.copy2(os.path.join(W, 'data', f), os.path.join(OUT, 'data', f))
shutil.copy2(os.path.join(W, 'pf-check.json'), os.path.join(OUT, 'data', 'pf-check.json')); shutil.copy2(os.path.join(W, 'shots-pf', 'pf-shots.json'), os.path.join(OUT, 'data', 'pf-shots.json'))
for f in ('pf_build.py', 'pf_html.py', 'pf.template.html', 'pf_shots.js', 'pf_sheets.py', 'pf_package.py', 'fitkit.py', 'yr_build.py', 'wb_badge.py'):
    shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source-main348', f))
for f in ('parts-flow-sample.html', 'parts-flow-fields.md', 'm348-01-加工单受理到出售.png'): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
B = json.load(open(os.path.join(W, 'data', 'parts-flow.json'), encoding='utf-8'))
inputs = {'artRequestsTop': top, 'artRequests': {'path': 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'sha256': sha(AR)},
          'copyRules': {'path': 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md', 'sha256': sha(RULES)},
          'captures': B['captures'], 'measured': B['measured'], 'staging347': 'unchanged, SHA256SUMS 277017c9… verified file by file',
          'fixture': 'Starship-Unreal-Lab/Builds/Wayfarer-Playable-348-r2/Windows/WayfarerCandidate/Automation/Verification/save_package_7bd66225a0e243bd99262a59ad5ac582/campaign-unreal.json',
          'repairE348_01': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main347r1', 'sha256sums': R1SUMS},
          'reuseList': 'parts-flow-fields.md §三', 'checks': {'build': chk['checks'], 'shots': shots['checks']}}
json.dump(inputs, open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-UI-11 MAIN348 · 加工单受理 → 外港 → 领取 → 出售\n\n'
    '- `player/`：有变化的无标注帧 × 720p / 1080p：`pf-accepted`（启明受理后，只写剩余航程）、`pf-away`（石脊，外港只显示剩余 1 段航程）、'
    '`pf-ready`（启明第 6 周期，领取成品）、`pf-sell`（交易 · 工程配件，本港报价与异港预估分开，价格留空，成本 808 CR）。\n'
    '- `parts-flow-sample.html`：可点样板（`?r=720|1080`）。`parts-flow-fields.md`：E348-01 修正（staging-main347r1）、MAIN347 留白回填、复用清单（ART-UI-05 与现装实拍，路径与 SHA）、实测与规则出处、给 Codex 的口径与待测项。\n'
    '- `m348-01-加工单受理到出售.png`：对照板。`data/`：出帧与截图检查（%d + %d 项全过）。`source-main348/`：可复现脚本。\n' % (chk['checks'], shots['checks']))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files), 'files; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
