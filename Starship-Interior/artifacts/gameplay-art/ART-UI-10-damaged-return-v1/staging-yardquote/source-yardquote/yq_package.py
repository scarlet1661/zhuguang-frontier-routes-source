# ART-UI-10 · 船坞报价对照 (Claude): freezes staging-yardquote - six unannotated player frames (自备件 / 港供件 / 余额不足 x 720p / 1080p), the
# review board, yardquote.md, yardquote.json, yq-check.json, inputs.json (base captures, fonts, installed control code, the referenced frozen
# ART-UI-10 frames with SHA) and the source. ART-UI-10 staging-p0 and staging-e325 are only read. Refuses if a check failed, a referenced
# frame no longer matches its package SHA256SUMS, or staging-yardquote exists.
# Usage: python yq_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-yardquote'); SRC = os.path.join(K, 'source-yardquote'); PKG = os.path.join(K, 'staging-yardquote')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
UI10 = 'Starship-Interior/artifacts/gameplay-art/ART-UI-10-damaged-return-v1/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
CHK = json.load(open(os.path.join(W, 'yq-check.json'), encoding='utf-8')); assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
YQ = json.load(open(os.path.join(W, 'data', 'yardquote.json'), encoding='utf-8'))
REF = [('staging-p0', 'player/a5-1080.png', 'a5 自备件报价'), ('staging-p0', 'player/a5-720.png', 'a5 自备件报价'), ('staging-p0', 'player/a6-1080.png', 'a6 写盘失败 · 重试彻修'),
       ('staging-p0', 'player/a6-720.png', 'a6 写盘失败 · 重试彻修'), ('staging-e325', 'player/b4-1080.png', 'b4 港供件未报价：置灰 + 原因'), ('staging-e325', 'player/b4-720.png', 'b4 港供件未报价：置灰 + 原因')]
REFSHA = {}
for pkg, rel, _ in REF:
    sums = dict(reversed(l.split('  ', 1)) for l in open(rp(UI10 + pkg + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines())
    assert sums[rel] == sha(rp(UI10 + pkg + '/' + rel)), (pkg, rel); REFSHA[UI10 + pkg + '/' + rel] = sums[rel]
INPUTS = [YQ['bases']['1080']['path'], YQ['bases']['720']['path']]
INPUTS = [os.path.relpath(p, ROOT).replace('\\', '/') for p in INPUTS] + [
    'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Bold', 'Medium', 'Regular')] + [
    'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf', RT + 'Private/WayfarerWorkbench298.inl', RT + 'Private/WayfarerWorkbenchColors.h',
    RT + 'Private/WayfarerClientHUD.cpp', 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
    'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-10-dock-gaps-main335-review.json',
    UI10 + 'staging-p0/SHA256SUMS.txt', UI10 + 'staging-e325/SHA256SUMS.txt', UI10 + 'staging-main334/SHA256SUMS.txt']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
V = YQ['validation']; ST = YQ['states']
row = lambda key: '<br>'.join('%s　%s' % (a, b.replace('{blank}', '＿').replace('|', '\\|')) for a, b in ST[key]['rows'])
btn = lambda key: ' · '.join(c + ('（置灰）' if k == 'disabled' else '（主）' if k == 'primary' else '') for c, k in ST[key]['buttons'])
md = ['# 船坞报价对照（ART-UI-10 · staging-yardquote）', '',
      '保留 ART-UI-10 两个交付包（staging-p0、staging-e325 只读，未改）。用现装 F2 控件做三张船坞报价：自备件、港供件、余额不足；待定价格留空，已有画面直接引用。没有改 Unreal、存档或任何冻结包。', '',
      '## 三态', '', '| 状态 | 情境 | 右栏（彻修报价） | 按钮 | 动作旁一行 |', '|---|---|---|---|---|',
      '| 自备件 | A 线结算后，余额 830 CR，左推进限功 69%%，备件柜 1 / 2 | %s | %s | — |' % (row('own'), btn('own')),
      '| 港供件 | B 线结算后，余额 2983 CR，左推进受损 39%%，备件柜 0 / 2 | %s | %s | — |' % (row('port'), btn('port')),
      '| 余额不足 | 到港还没结算委托，余额 0 CR，自备件可用 | %s | %s | 余额不足，还缺 ＿ CR。 |' % (row('short'), btn('short')), '',
      '中栏都是「左推进机组」「左推进舱装甲」「备件柜」三行和底部「余额」；左栏 F2 列表在「补给 6」后加「船坞 7」（选中）。＿ 为待定数值的位置，接入后按报价填；还缺 = 合计 − 余额。', '',
      '## 画法与核对（`yq-check.json` %d / %d）' % (sum(CHK['run'].values()), CHK['checks']), '',
      '- 底图：Shipping 实拍 `%s`、`%s`（启明港 F2 补给页），SHA 见 `inputs.json`。' % tuple(os.path.relpath(YQ['bases'][r]['path'], ROOT).replace('\\', '/') for r in ('1080', '720')),
      '- 控件照现装代码：F2 列表行（选中 252622 + 4 px 琥珀竖条）、Row298 / DataRow（标签 HarmonyOS Medium 18 Secondary，文字值 Medium 22，金额 BarlowSemiCondensed-SemiBold 26）、Line（Regular 17）、BenchAction 主按钮 ffb547 / 普通 142024 + 4e6c72 边 / 置灰 131c1f + 2c3a3f 边与 56686c 字；交易页同款底部余额行。',
      '- 先用同一套绘制把实拍补给页重画一遍：标题、数据行、列表行、按钮的字形框与实拍相差 1080p ≤ %d px、720p ≤ %d px；列表行高、按钮高与位置从实拍量取（720p 不是 1080p 的精确 2/3）。' % (V['1080']['maxAbs'], V['720']['maxAbs']),
      '- 编辑框以外的像素与实拍完全相同；玩家图不含说明词。', '',
      '## 已有画面（直接引用，不重画）', '', '| 文件 | SHA256 | 用途 |', '|---|---|---|'] + [
      '| `%s%s/%s` | `%s` | %s |' % (UI10, p, r, REFSHA[UI10 + p + '/' + r], c) for p, r, c in REF] + [
      '', '- 还没有报价时不用本组：沿用 e325 b4，确认置灰 +「港供件和工时尚未报价。」。写盘失败沿用 a6：「彻修未保存，余额、备件和船况未变。」+「重试彻修」。',
      '- 自备件、港供件两态画的是报价齐全时的样子，空格只是数值待定的位置；真缺价时不可提交，按 E325 与 MAIN335 回执 E335-03 置灰（ART-UI-10 a5 里工时留空而确认可按，以本条为准）。',
      '- 件源按 MAIN335 回执 E335-02：本组是柜内一包（「柜内 1 → 0」，柜格少一件）；用已领在手的一包时写「抢修包 ×1　手中 1 → 0」，柜格不变；港供件不扣舰用件。', '',
      '## 数据来源', '', '- 备件柜：`economy.repair_kits` / `kit_issued`（现装）。余额：`credits`（现装）。',
      '- 检测行：每侧推进可用度与破口——正式航次还没有，见 `staging-main334/dock-gaps.md` 的 G0。',
      '- 港供件、工时、合计、修后余额、还缺金额：价格待定，留空。', '',
      '## 文件', '', '- `player/yq-<own|port|short>-<720|1080>.png`：6 张无标注玩家图。', '- `yq-01-船坞报价对照.png`：对照板（有标注，不是玩家图）。',
      '- `data/yardquote.json`（底图、校准、逐控件字形框、三态内容）、`yq-check.json`、`inputs.json`、`source-yardquote/`。']
open(os.path.join(W, 'yardquote.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-10 · 船坞报价对照（staging-yardquote）', '', '用现装 F2 控件在实拍底图上画三张船坞报价：自备件、港供件、余额不足；待定价格留空，ART-UI-10 已有的 a5、a6、e325 b4 直接引用。ART-UI-10 staging-p0、staging-e325 未改。', '',
    '详见 `yardquote.md`。']))
json.dump({'inputs': FP, 'referencedFrames': REFSHA, 'generator': 'yq_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files = {'README.md': os.path.join(W, 'README-package.md'), 'yardquote.md': os.path.join(W, 'yardquote.md'), 'yq-check.json': os.path.join(W, 'yq-check.json'),
         'inputs.json': os.path.join(W, 'inputs.json'), 'data/yardquote.json': os.path.join(W, 'data', 'yardquote.json'), 'yq-01-船坞报价对照.png': os.path.join(W, 'yq-01-船坞报价对照.png')}
for n in sorted(os.listdir(os.path.join(W, 'player'))): files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if n.endswith('.py'): files['source-yardquote/' + n] = os.path.join(SRC, n)
assert len([f for f in files if f.startswith('player/')]) == 6
assert not os.path.exists(PKG), 'staging-yardquote exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == hh, rel
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(PKG) for f in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
