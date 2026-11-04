# ART-UI-11 p1 · 启明港船坞流程 (Claude, MAIN338): freezes staging-p1 - one clickable entry for the whole emergency return (p0r2 sample +
# the 启明港 line onto the F2 shipyard page), the 6 shipyard states the ART-UI-10 quote set never had a player image for (720p / 1080p,
# unannotated), the review board, yard-fields.md (flow, field and button map, the missing engineering fields), data, checks, inputs, source.
# ART-UI-10 yardquote originals and the p0 / p0r1 frames are loaded by path, never copied. Refuses if a check fails or staging-p1 exists.
# Usage: python yp_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-p1'); SRC = os.path.join(K, 'source-p1'); PKG = os.path.join(K, 'staging-p1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
YP = json.load(open(os.path.join(W, 'yp-check.json'), encoding='utf-8')); SH = json.load(open(os.path.join(W, 'shots', 'er-shots.json'), encoding='utf-8'))
KY = json.load(open(os.path.join(W, 'keys-p1.json'), encoding='utf-8')); YF = json.load(open(os.path.join(W, 'data', 'yardflow.json'), encoding='utf-8'))
run = {'shipyard frame build (%d) passed' % YP['checks']: YP['passed'], 'browser checks (%d) passed, no page errors' % SH['checks']: SH['passed']}
run['ArtRequests top is MAIN338'] = 'MAIN338' in [l for l in open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## MAIN')][0]
run['keyboard fixes still hold on the p1 entry (hold C, Tab / Enter, 720p and 1080p)'] = not any(v['reproduced'] for v in KY['cases'].values())
eq = {}
for key, v in SH['shots'].items():
    shot = np.asarray(Image.open(os.path.join(W, 'shots', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
OWN = sorted(os.listdir(os.path.join(W, 'player')))
run['own frames are exactly the 6 new shipyard states x 2'] = OWN == sorted('%s-%s.png' % (f_, r_) for f_ in ('yd-port', 'yd-cancel', 'yd-fail-own', 'yd-fail-port', 'yd-done-own', 'yd-done-port') for r_ in ('720', '1080'))
PKGS = {GA + 'ART-UI-10-damaged-return-v1/staging-yardquote': '8c521b0f', GA + 'ART-UI-11-emergency-return-v1/staging-p0': 'fe64b57f',
        GA + 'ART-UI-11-emergency-return-v1/staging-p0r1': 'c831c71f', GA + 'ART-UI-11-emergency-return-v1/staging-p0r2': 'bc8f4de9', GA + 'ART-UI-04-first-interception-v1/staging-p0r2': 'a89f176d'}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
CITES = [(RT + 'Private/WayfarerWorkbench298.inl', 'else if(DockSection==TEXT("supply"))Supply332(Mid,Right);', 'F2 页面分派（补给 6 已装，船坞 7 待加）'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'if(!SupplyError.IsEmpty())Line(Detail,SupplyError);', '失败原因写在右栏（补给页同款）'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'if(!Repeat&&BenchEnter){auto Act=BenchEnter;Act();}', 'Enter 触发工作台主动作'),
         (RT + 'Private/WayfarerSession.cpp', 'return Failure(TEXT("保存失败，本次操作未生效。"));', '写盘失败不改状态'),
         (RT + 'Private/WayfarerEconomy.cpp', 'else if(Kind.StartsWith(TEXT("kit_"))){', 'kit_ 前缀走 ApplyKitEntry 重放'),
         (RT + 'Private/WayfarerEconomy.cpp', 'if(Kind==TEXT("kit_install")&&!Has(M(D,"ship_drive"),"patch_rules"))return false;', '临修装件 kit_install（MAIN337）'),
         (RT + 'Private/WayfarerViewTrade.cpp', 'else if(In(Kind,{"maintenance","kit_buy"}))Upkeep-=I(Row,"delta");', '维护支出只计 maintenance / kit_buy'),
         (RT + 'Private/WayfarerDriveDamage.cpp', 'return Make({{"port_drive",Side()},{"starboard_drive",Side()}});', '每侧推进存档'),
         (RT + 'Private/WayfarerDriveDamage.cpp', '{"capacity",1.},{"breached",false},{"patched",false}', '每侧字段 capacity / breached / patched')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
R336 = json.load(open(rp(DOC + 'ArtContracts/ART-UI-10-dock-acceptance-main336-review.json'), encoding='utf-8'))
run['ledger kind follows the MAIN336 receipt (yard_repair)'] = any('yard_repair' in d for d in R336['engineeringDecisions'])
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'er-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-emergency-return-main338-review.json',
                DOC + 'ArtContracts/ART-UI-10-dock-acceptance-main336-review.json', DOC + 'ArtContracts/ART-UI-10-dock-gaps-main335-review.json',
                'Starship-Unreal-Lab/Automation/Evidence/Drive336/20261103-185418-318383/journey.json', 'Starship-Unreal-Lab/Automation/Evidence/FieldPatch337/20261103-191223-409063/journey.json'} |
                {p + '/SHA256SUMS.txt' for p in PKGS} | {YF['bases'][r]['path'].replace('\\', '/').split('游戏/')[-1] for r in YF['bases']} |
                {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')} |
                {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'yp_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cite = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
YQP = GA + 'ART-UI-10-damaged-return-v1/staging-yardquote/player/'
md = ['# 启明港船坞流程 · 字段与按钮映射（ART-UI-11 · staging-p1）', '',
      '依据 ArtRequests MAIN338「给 Claude」与回执 `ART-UI-11-emergency-return-main338-review.json`（allowedNext：复用 ART-UI-10 自备件、港供件与余额不足原图，不新增待定价格与重复渲染）；开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。', '',
      '## 入口', '',
      '- `emergency-sample.html` 是整段紧急返港的唯一可点入口：截击结束 → 去向框 → 远望站或启明港线 → 交回手动 / 重新接管 → 远望站停靠续运；启明港线在「下一时刻」抵达后接着进入船坞。',
      '- 键盘修复沿用 p0r2：C、X、Enter 只在按下那一刻生效；重画后焦点留在原控件。本入口上复测两项都不再复现（`data/keys-p1.json`）。',
      '- 卡外按钮：「直接到启明港船坞」；「下次彻修写盘失败一次」（默认开，测试注入）；「柜内无件」「余额不足」两份 UI-10 原图作参照。', '',
      '## 船坞这一段', '', '| 刻 | 画面 | 来源 | 主动作 | 存档变化 |', '|---|---|---|---|---|',
      '| 8 抵达，自备件报价 | `yq-own` | UI-10 原图，按原路径引用 | 确认彻修（Enter） | 无 |',
      '| 8 改用港供件 | `yd-port` | p1 补画（UI-10 只有 e325 的 HTML 状态 a5p） | 确认彻修 | 无；自备件写「不用」，柜格不变 |',
      '| 8 取消报价 | `yd-cancel` | p1 补画 | 查看报价 | 无 |',
      '| 9 写盘失败 | `yd-fail-own` / `yd-fail-port` | p1 补画 | 重试彻修（原位） | 无：柜、已领件、余额、港存、船况、账本都不动 |',
      '| 10 彻修完成 | `yd-done-own` / `yd-done-port` | p1 补画 | — | 一次提交：自备件扣柜内 1 件（港供件不扣舰用件）；扣款一次；该侧可用度回 1、破口与临修标记清除；账本一笔 |',
      '| 参照 | `yq-port`（柜内无件，另一份存档）、`yq-short`（余额不足） | UI-10 原图 | — | 本入口不再接续 |', '',
      '- **读数**：船坞页沿用 UI-10 A 线存档，即左推进限功 69%、柜 1 / 2、余额 830 CR；本例实测是右推进 67%（Drive336）。接入时，检测行按受损的那一侧写「右推进机组」「右推进舱装甲」；未临修写「受损 67%」，临修后写「限功 83%」（FieldPatch337 实测 0.8333）。p1 没有为换侧而重画原图，这是回执的要求。',
      '- **从停靠看出哪侧受损**：停靠启明港后按 F2，推进受损时默认落在「船坞 7」。中栏检测结果只列受损项，并写明是哪一侧。',
      '- 待定价格（港供件、工时、合计、修后余额、扣款、扣款后的余额）一律留空，没有新增价格项。', '',
      '## 按钮与命令', '', '| 控件 | 键 | 何时 | 命令 | 结果 |', '|---|---|---|---|---|',
      '| 确认彻修 | Enter、鼠标 | 报价齐全（缺价时置灰，见 E325） | `yard:commit {quote_id}` | 一次写盘；失败进第 9 刻，成功进第 10 刻 |',
      '| 改用港供件 / 改用自备件 | 鼠标、Tab + Enter | 报价或失败时 | `yard:source port` / `yard:source own` | 重新报价，件源切换；不写盘 |',
      '| 取消报价 | 鼠标、Tab + Enter | 报价或失败时 | `yard:cancel` | 回到机组详情；不写盘 |',
      '| 查看报价 | Enter、鼠标 | 取消后 | `yard:quote` | 回到上次的件源 |',
      '| 重试彻修 | Enter、鼠标 | 写盘失败后 | `yard:commit {quote_id}`（同一报价；提交前复核） | 成功只生效一次 |', '',
      '## 缺失的工程字段与规则', '',
      '1. **港口服务能力**：`ports.<id>.services.yard`（首个为启明）。F2 列表只在有船坞的港出「船坞 7」，现装 F2 分派在 %s。' % cite['F2 页面分派（补给 6 已装，船坞 7 待加）'],
      '2. **F2 默认页**：停靠在有船坞的港且 `ship_drive` 任一侧 `capacity < 1` 或 `breached` 时，F2 默认打开「船坞 7」。',
      '3. **检测结果**：由 `ship_drive.<侧>.{capacity, breached, patched}`（%s）逐侧生成。机组行写「<侧>推进机组」：未临修写「受损 N%%」，临修后写「限功 N%%」，N 取整。甲块行在 `breached` 时写「<侧>推进舱装甲　破口」。完好项不列。' % cite['每侧字段 capacity / breached / patched'],
      '4. **报价对象 `YardQuote`**：港口、所修各侧及其甲块、件源（`own` 或 `port`；`own` 时件来自柜内或手中，E335-02）、港供件价、工时、设施费、合计、修后余额、`quote_id`。`quote_id` 由报价目标、伤情、件源库存、价格和余额算出，不用账本条数（E335-03）。任一必需价格缺失时确认置灰，鼠标与 Enter 同效（E325）。',
      '5. **一次提交**：确认和重试都先复核 `quote_id`，然后在一次写盘里完成以下各项：自备件按实际件源扣 1（柜内或手中），港供件不扣舰用件；余额减合计；所修各侧 `capacity = 1`、`breached = false`、`patched = false`，未报价的侧保留原状；账本加一笔 `yard_repair`。',
      '6. **防重复**：同一 `quote_id` 只能生效一次。成功后再次触发确认或重试（连点、按住 Enter、读档后重放）都不再扣件、扣款或记账。Enter 只认按下那一刻，同 p0r2 的 C。',
      '7. **写盘失败**：现装写盘失败时不改状态（%s）。船坞页在动作旁写「彻修未保存，余额、备件和船况未变。」，主动作原位改为「重试彻修」，报价和件源保留。失败原因的位置与补给页相同（%s）。' % (cite['写盘失败不改状态'], cite['失败原因写在右栏（补给页同款）']),
      '8. **账本 `yard_repair`**（MAIN336 回执预留）：每笔记港口、所修各侧、件源、用件数 0 或 1、`delta = −合计`。需要显式重放：现装 kit_ 前缀会交给 ApplyKitEntry（%s），所以不要以 kit_ 开头。还要计入维护支出：现装只计 maintenance 和 kit_buy（%s）。采购件的成本已在 kit_buy 计过，复盘不再计一次。' % (cite['kit_ 前缀走 ApplyKitEntry 重放'], cite['维护支出只计 maintenance / kit_buy']),
      '9. **完成回执**：右栏写一份回执：用件或港供件、工时、扣款各一行，下面一句「已记入账本。」。中栏写正常、完好和柜格；余额为扣款后的数（价格待定时留空）。不弹第二个通知。',
      '10. **Enter 即主动作**：工作台 Enter 触发当前主动作，现装已经忽略连发（%s）。船坞页沿用这一点；去向框里的 C 也要照此只认按下那一刻（p0r2）。焦点在某个按钮上时，Enter 交给该按钮。' % cite['Enter 触发工作台主动作'],
      '11. **与临修的关系**：临修装件已记作 `kit_install`（%s，MAIN337）。彻修读取 `patched` 只是为了显示「限功」，不需要先临修；用自备件彻修时扣的是另一件，不能和临修装过的那件重复。' % cite['临修装件 kit_install（MAIN337）'], '',
      '## 已有画面（直接引用，不重画）', '', '| 文件 | SHA256 | 用途 |', '|---|---|---|'] + [
      '| `%s%s-%s.png` | `%s` | %s |' % (YQP, f_, r_, sha(rp(YQP + '%s-%s.png' % (f_, r_))), u) for f_, u in (('yq-own', '第 8 刻自备件报价'), ('yq-port', '参照：柜内无件'), ('yq-short', '参照：余额不足')) for r_ in ('720', '1080')] + [
      '| `%sART-UI-11-emergency-return-v1/staging-p0/`、`staging-p0r1/` 的关键帧 | 见各包 SHA256SUMS | 第 1–7 刻 |' % GA, '',
      '`yp_build.py` 用同一套控件重建三张 UI-10 原图，结果逐字节相同，所以这三张图上的点击区与原图像素对齐。', '',
      '## 核对', '',
      '`er-check.json` %d 项全过。' % len(run),
      '- 船坞出帧 %d 项：实拍补给页重建偏差不超过 2 px；修改框外像素与实拍相同；两档控件一致；玩家图不含说明词。' % YP['checks'],
      '- 浏览器 %d 项，含两档：自备件线失败、Enter 重试、只扣一次；港供件线柜格不动；取消与查看报价；关掉失败注入后一次成功；按住 Enter 只提交一次；从截击结束用键盘一路走到彻修完成。' % SH['checks'],
      '- 每张卡片与所用画面逐像素相同；引用的冻结包逐字节完好；%d 处现装事实仍在源码中。' % len(CITES)]
open(os.path.join(W, 'yard-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · 启明港船坞流程（staging-p1）', '',
    '把紧急返港的启明港线接到 ART-UI-10 船坞报价：停靠后在船坞页看出哪侧受损，可选自备件或港供件。写盘失败后原位重试，成功只扣一次、记一笔，待定价格留空。', '',
    '- `emergency-sample.html`：整段紧急返港的唯一可点入口（含 p0r2 的键盘修复）。', '- `player/`：p1 补画的 6 个船坞状态 × 720p / 1080p，无标注；UI-10 原图和 p0 / p0r1 关键帧按原路径读取。',
    '- `yp-01-船坞流程.png`：审阅板。`yard-fields.md`：流程、字段与按钮映射、缺失的工程字段。`data/`、`er-check.json`、`inputs.json`、`source-p1/`。', '',
    '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'yard-fields.md': os.path.join(W, 'yard-fields.md'), 'emergency-sample.html': os.path.join(W, 'emergency-sample.html'),
         'yp-01-船坞流程.png': os.path.join(W, 'yp-01-船坞流程.png'), 'er-check.json': os.path.join(W, 'er-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/yardflow.json': os.path.join(W, 'data', 'yardflow.json'), 'data/sample-states.json': os.path.join(W, 'data', 'sample-states.json'),
         'data/yp-check.json': os.path.join(W, 'yp-check.json'), 'data/er-shots.json': os.path.join(W, 'shots', 'er-shots.json'), 'data/keys-p1.json': os.path.join(W, 'keys-p1.json')}
for n in OWN: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)): files['source-p1/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-p1 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel_, s_ in files.items():
    dst = os.path.join(tmp, *rel_.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(s_, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r_.split('/'))), r_) for r_ in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel_ = line.split('  ', 1); assert sha(os.path.join(PKG, *rel_.split('/'))) == hh, rel_
size = sum(os.path.getsize(os.path.join(dp, f_)) for dp, _, fs in os.walk(PKG) for f_ in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'checks', len(run), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
