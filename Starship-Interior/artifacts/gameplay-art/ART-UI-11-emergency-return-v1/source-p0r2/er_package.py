# ART-UI-11 · 键盘小修 p0r2 (Claude): freezes staging-p0r2 - the two keyboard cases retested on staging-p0r1 (both reproduced at 720p and
# 1080p), the fixed sample (template only, no frame redrawn: p0r1 / p0 frames by path), the retest script and the before / after records,
# the regression run of the p0r1 browser checks, and keys-test.md. Refuses if a check fails or staging-p0r2 exists.
# Usage: python er_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-p0r2'); SRC = os.path.join(K, 'source-p0r2'); PKG = os.path.join(K, 'staging-p0r2')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'
BEF = json.load(open(os.path.join(W, 'keys-before-p0r1.json'), encoding='utf-8')); AFT = json.load(open(os.path.join(W, 'keys-after-p0r2.json'), encoding='utf-8'))
SH = json.load(open(os.path.join(W, 'shots', 'er-shots.json'), encoding='utf-8'))
run = {}
run['ArtRequests top is MAIN338'] = 'MAIN338' in [l for l in open(rp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## MAIN')][0]
RCPT = json.load(open(rp('Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-emergency-return-main338-review.json'), encoding='utf-8'))
run['receipt E338-01 / E338-02 are the two retested cases'] = [x['id'] for x in RCPT['blockingAuthorRepairs']] == ['E338-01'] and [x['id'] for x in RCPT['smallFollowup']] == ['E338-02'] and RCPT['packageSha256sums'].startswith('c831c71f')
# ---- the field map, corrected where MAIN338 says the port order source was wrong (p0r1 text otherwise unchanged)
FM = open(os.path.join(K, 'staging-p0r1', 'er-fields.md'), encoding='utf-8').read()
FIX = [('# 带伤紧急返港 · 字段与按钮映射（ART-UI-11 · staging-p0）', '# 带伤紧急返港 · 字段与按钮映射（ART-UI-11 · staging-p0r2）'),   # p0r1's copy kept p0's title
       ('按目录坐标，航路中点离远望站最近，其次是启明港，再次是石脊矿港（`WayfarerCatalog.cpp:13`）；直线距离仍然留空。',
        '**三港排序的出处（MAIN338 纠正）**：工程用同一船位、同一星系参考系推算距离。本样板设定的航路中点，三港由近到远是远望站、石脊矿港、启明港；现装截击发生在石脊进近区，那里最近的是石脊矿港（`Docs/ArtContracts/ART-UI-11-emergency-return-main338-review.json` 的 engineeringDecisions）。p0 / p0r1 写的「按目录坐标，远望站、启明港、石脊矿港」不对：目录里的旧港区坐标不能作为距离、排序或安全依据。画面行序沿用 p0r1（远望站、启明港、石脊矿港），只作示意；实装按距离排序。没有权威距离输入时不显示估值，画面中仍是空格。'),
       ('三行按距离由近到远（p0r1 改）。', '实装按距离由近到远，画面行序为示意，见「情境」（p0r1 改词，p0r2 纠正出处）。'),
       ('框打开时航行台不画接管标，与遭遇框同理。', '框打开时航行台不画接管标，与遭遇框同理。在正式支持途中改航之前，不暴露无效按钮（MAIN338）。'),
       ('安全判据和可达性由工程定。', '安全判据和可达性由工程定；距离与排序用同一船位、同一星系参考系，旧港区坐标和示意图不作安全证明（MAIN338）。'),
       ('在 diversion 港停靠即清除；途中交回手动、读档都不清。', '在 diversion 港停靠并且写盘成功后才清除；途中交回手动、读档都不清（MAIN338）。'),
       ('## 核对', '## 核对（p0r1 的结果；p0r2 的复测与回归见 `keys-test.md`）')]
for a, b in FIX:
    assert FM.count(a) == 1, a[:40]; FM = FM.replace(a, b)
L3 = [l for l in FM.split('\n') if l.startswith('依据 ArtRequests MAIN336')]; assert len(L3) == 1
FM = FM.replace(L3[0], '依据 ArtRequests MAIN336、MAIN337 与 MAIN338「给 Claude」，回执 `ART-UI-11-emergency-return-main338-review.json`；开工和冻结前读过《玩家界面文案必读》。本文件是 staging-p0r1 字段映射的修订版：只改了三港排序的出处，并补入回执里的工程决定。p0r2 的可点样板是 `emergency-sample.html`，画面全部复用（p0r1 的 4 帧在 `../staging-p0r1/player/`，其余 10 帧在 `../staging-p0/player/`）。键盘复测见 `keys-test.md`。没有改 Unreal、存档或任何冻结包。', 1)
run['field map: wrong order source removed, MAIN338 source in'] = '按目录坐标，航路中点离远望站最近' not in FM and '远望站、石脊矿港、启明港' in FM
open(os.path.join(W, 'er-fields.md'), 'w', encoding='utf-8', newline='\n').write(FM)
run['before: hold C reproduced at 720p and 1080p (p0r1)'] = all(BEF['cases']['holdC:%d' % r]['reproduced'] for r in (720, 1080))
run['before: Tab / Enter focus reproduced at 720p and 1080p (p0r1)'] = all(BEF['cases']['tabEnterFocus:%d' % r]['reproduced'] for r in (720, 1080))
run['after: hold C keeps the pane on 交付地 until release, a new press confirms'] = not any(AFT['cases']['holdC:%d' % r]['reproduced'] for r in (720, 1080))
run['after: Enter keeps focus on 启明港, the next Tab reaches 石脊矿港'] = not any(AFT['cases']['tabEnterFocus:%d' % r]['reproduced'] for r in (720, 1080))
run['held C really auto-repeated in both runs (>= 10 repeats)'] = all(d['cases']['holdC:%d' % r]['repeats'] >= 10 for d in (BEF, AFT) for r in (720, 1080))
run['p0r1 browser checks still pass on p0r2 (%d)' % SH['checks']] = SH['passed']
eq = {}
for key, v in SH['shots'].items():
    shot = np.asarray(Image.open(os.path.join(W, 'shots', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its reused frame pixel for pixel (%d)' % len(eq)] = all(v == 0 for v in eq.values())
PKGS = {GA + 'ART-UI-11-emergency-return-v1/staging-p0': 'fe64b57f', GA + 'ART-UI-11-emergency-return-v1/staging-p0r1': 'c831c71f', GA + 'ART-UI-04-first-interception-v1/staging-p0r2': 'a89f176d'}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'er-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def row(d, key):
    c = d['cases'][key]
    if key.startswith('holdC'): return '按住时 `%s`，松开后 `%s`，再按 `%s`（按下 %d 次，其中自动连发 %d 次）' % (c['whileHeld']['step'], c['afterRelease']['step'], c['afterSecondPress']['step'], c['keydowns'], c['repeats'])
    seq = c['sequence']; return 'Enter 后 `%s`，焦点 `%s`；再按 Tab，焦点 `%s`' % (seq[2][1]['step'], seq[2][1]['focus'], seq[3][1]['focus'])
md = ['# 键盘复测与小修（ART-UI-11 · staging-p0r2）', '',
      '对应 MAIN338 回执 E338-01（按住 C 跳过选择）和 E338-02（键盘选港后行焦点丢失）。以 staging-p0r1 为基线，复测这两个键盘问题。两个问题在 720p 和 1080p 都能复现，只修了这两处：改了样板模板（`source-p0r2/er.template.html`），没有重画任何画面。p0r1 自有帧从 `../staging-p0r1/player/` 读取，其余从 `../staging-p0/player/` 读取。没有改 Unreal、存档或任何冻结包。', '',
      '## 复测方法', '',
      '- 脚本 `source-p0r2/er_keys.js`（playwright-core + Edge，无头），在 `?card=1` 的玩家画面上用真实按键操作，逐个记录 keydown / keyup。',
      '- **① 按住 C 一秒**：在「已脱离截击艇」按下 C，500 ms 后每 33 ms 一次自动连发（`repeat = true`，与按住键时浏览器的行为相同），满一秒后松开，再单按一次 C。',
      '- **② Tab / Enter**：去向框打开（默认选中交付地）后，Tab 两次到启明港，按 Enter，再按 Tab。', '',
      '## 结果', '', '| 用例 | 期望 | p0r1（修前） | p0r2（修后） |', '|---|---|---|---|']
for r in (720, 1080):
    md.append('| ① 按住 C · %dp | 按住期间和松开后都停在去向框、选中交付地（`k2-contract`）；松开再按才确认 | %s | %s |' % (r, row(BEF, 'holdC:%d' % r), row(AFT, 'holdC:%d' % r)))
for r in (720, 1080):
    md.append('| ② Tab / Enter · %dp | Enter 后选中启明港（`k2-yard`），焦点留在 `yard`；再按 Tab 焦点到 `contract` | %s | %s |' % (r, row(BEF, 'tabEnterFocus:%d' % r), row(AFT, 'tabEnterFocus:%d' % r)))
md += ['', '- ① 修前：按住时第一次自动连发就确认了刚打开的去向框，直接「继续前往石脊矿港」，玩家来不及选。',
       '- ② 修前：Enter 选中启明港后整块重画，焦点掉到页面，下一次 Tab 回到第一行远望站。', '',
       '## 改法（样板）', '',
       '- C、X 只在按下那一刻生效：忽略 `repeat` 的 keydown，并且同一个键要先 keyup 才能再次触发。',
       '- 重画时，原来有焦点的控件若还在，就把焦点放回去；去向行选中后焦点留在该行，Tab 顺序不变（远望站 → 启明港 → 石脊矿港 → 主动作）。', '',
       '## 给 Codex（接入时同样要做到）', '',
       '1. 去向框由按下 C 打开；同一次按住产生的连发不能触发框里的主动作。只认 `!InKeyEvent.IsRepeat()`，或在 KeyUp 之前不接受第二次 C。现装 C 按住时是否连发未在实机测；这一条是去向框接入后的验收项。',
       '2. 去向行用键盘选中后，Slate 焦点留在该行，不要因为重建控件丢失焦点。若控件重建，按行 id 恢复焦点。',
       '3. 两项都按 `er_keys.js` 的步骤在 720p、1080p 实机各测一次：按住 C 一秒不确认；Enter 选启明港后 Tab 到石脊矿港。', '',
       '## 回归', '',
       'p0r1 的浏览器检查（`source-p0r2/er_shots.js`，去掉了只适用于 p0r1 的帧路径前缀规则）在 p0r2 上 %d 项全过。三段操作、启明港线交回手动、连按两次 C 不改航、Tab 顺序都在其中。每张卡片与所用画面逐像素相同。`er-check.json` %d 项全过。' % (SH['checks'], len(run)), '',
       '## 文件', '', '- `emergency-sample.html`：修后的可点样板，与 staging-p0 / staging-p0r1 同级放置即可打开。',
       '- `data/keys-before-p0r1.json`、`data/keys-after-p0r2.json`：两次复测的逐键记录。`data/er-shots.json`：回归。`data/sample-states.json`。',
       '- `source-p0r2/`：`er.template.html`（改动处带 p0r2 注释）、`er_html.py`、`er_keys.js`、`er_shots.js`、`er_package.py`。']
open(os.path.join(W, 'keys-test.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · 键盘小修（staging-p0r2，MAIN338 E338-01 / E338-02）', '', '按住 C 不再连发确认去向框；Enter 选中启明港后焦点留在原处，Tab 顺序不乱。两处都先在 staging-p0r1 上复测复现，再改样板模板；画面全部复用。字段映射同步纠正三港排序的出处。', '',
    '- `keys-test.md`：复测方法、修前修后结果、给 Codex 的接入要求。', '- `er-fields.md`：p0r1 字段映射的修订版（排序出处、回执工程决定）。', '- `emergency-sample.html`：修后的可点样板。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'keys-test.md': os.path.join(W, 'keys-test.md'), 'er-fields.md': os.path.join(W, 'er-fields.md'), 'emergency-sample.html': os.path.join(W, 'emergency-sample.html'),
         'er-check.json': os.path.join(W, 'er-check.json'), 'data/sample-states.json': os.path.join(W, 'data', 'sample-states.json'),
         'data/keys-before-p0r1.json': os.path.join(W, 'keys-before-p0r1.json'), 'data/keys-after-p0r2.json': os.path.join(W, 'keys-after-p0r2.json'),
         'data/er-shots.json': os.path.join(W, 'shots', 'er-shots.json')}
for n in sorted(os.listdir(SRC)): files['source-p0r2/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-p0r2 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel_, s_ in files.items():
    dst = os.path.join(tmp, *rel_.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(s_, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r_.split('/'))), r_) for r_ in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel_ = line.split('  ', 1); assert sha(os.path.join(PKG, *rel_.split('/'))) == hh, rel_
print('PACKAGE', PKG, 'files', len(files) + 1, 'checks', len(run), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
