# ART-UI-11 MAIN339 r1 (Claude, 2026-11-03): freezes staging-main339r1 - 远望临停续运 carried through 石脊 (交付并卸货 -> unloading 8 U ->
# one settlement -> reload) with result frames of the same voyage, the 限速 tab badge on every frame of the damaged ship, and the E339-01
# shipyard flow (logic unchanged from staging-main339, frames redrawn with the badge). Frames unchanged since earlier packages load by path.
# Refuses if a check fails or the package exists. Usage: python m339r1_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main339r1'); SRC = os.path.join(K, 'source-main339r1'); PKG = os.path.join(K, 'staging-main339r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
YR, RW, RS, SH, KY = J('yr-check.json'), J('rw-check.json'), J('rs-check.json'), J('shots', 'er-shots.json'), J('keys-main339r1.json')
SJ, ST = J('data', 'shiji.json'), J('data', 'sample-states.json')
run = {'shipyard flow frames (%d) passed' % YR['checks']: YR['passed'], '远望站 transit frame (%d) passed' % RW['checks']: RW['passed'],
       '石脊 result frames (%d) passed' % RS['checks']: RS['passed'], 'browser checks (%d) passed, no page errors' % SH['checks']: SH['passed']}
# ArtRequests moved to MAIN340 while this round was built: its receipt closes E339-01 on staging-main339 (no blocking repair) and sets the
# fixture boundary this package already follows; MAIN340's own task (带伤再出航) is not part of this package
run['ArtRequests top is MAIN340 (read before freezing)'] = 'MAIN340' in [l for l in open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## MAIN')][0]
R340 = json.load(open(rp(DOC + 'ArtContracts/ART-UI-11-transit-main340-review.json'), encoding='utf-8'))
run['MAIN340 receipt: staging-main339 accepted, no blocking repair'] = R340['packageSha256sums'].startswith('ce7ae590') and R340['blockingAuthorRepairs'] == []
run['keyboard fixes still hold (hold C, Tab / Enter, 720p and 1080p)'] = not any(v['reproduced'] for v in KY['cases'].values())
eq = {}
for key, v in SH['shots'].items():
    if v['img'] is None: continue
    shot = np.asarray(Image.open(os.path.join(W, 'shots', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
NEWF = ('rw-transit', 'rs-unload-start', 'rs-unload-done', 'rs-reload-ledger', 'yh-own', 'yh-port', 'yh-cancel', 'yt-own', 'yt-port', 'yt-fail-own', 'yt-fail-port', 'yt-done-own', 'yt-done-port')
PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = the 13 frames of this round x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in NEWF for r_ in ('720', '1080'))
USED = sorted({p for st in ST['states'].values() if not st.get('text') for p in (st['ref'].values() if st.get('ref') else ST['paths'][st['frame']].values())})
REUSED = [p for p in USED if not p.startswith('player/')]
run['the entry uses only player/ frames of this package and earlier frozen frames by path'] = all(p.startswith(('player/', '../staging-p0/', '../staging-p0r1/', '../../ART-UI-04-')) for p in USED)
PKGS = {GA + 'ART-UI-10-damaged-return-v1/staging-yardquote': '8c521b0f', U11 + 'staging-p0': 'fe64b57f', U11 + 'staging-p0r1': 'c831c71f', U11 + 'staging-p0r2': 'bc8f4de9',
        U11 + 'staging-p1': '9f210ac9', U11 + 'staging-main339': 'ce7ae590', GA + 'ART-UI-04-first-interception-v1/staging-p0r2': 'a89f176d', GA + 'ART-UI-07-berth-handoff-v1/staging-p0': ''}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
WB = RT + 'Private/WayfarerWorkbench298.inl'
CITES = [(WB, 'if(UI.Limited&&!ShowDeliveryRetry())return TEXT("限速");', '受损限速时标签栏写「限速」'),
         (WB, 'Tabs->AddSlot().AutoWidth().VAlign(VAlign_Center)[Badge];', '标记跟在标签后'),
         (RT + 'Private/WayfarerInterface225.cpp', 'R.Limited=R.Limit<180||F.SaveFailed||G.EmergencyLighting()||Bypass||Deferred;', '上限 < 180 即受限'),
         (WB, 'BenchButton(TEXT("helm:deliver"),ShowDeliveryRetry()?TEXT("重试交付"):TEXT("交付并卸货")', '交付地 F1 牌「交付并卸货」'),
         (WB, 'if(G.Session.Stage()==TEXT("settled")&&G.Cargo.Busy()&&G.Cargo.TransferOutbound())', '交付成功后切到 F3 卸货'),
         (WB, 'Line(Right,Cargo.Busy()?(Cargo.TransferOutbound()?TEXT("本次卸货"):TEXT("本次装货")):TEXT("装卸"),30);', 'F3 右栏标题'),
         (WB, 'return Pending?FString::Printf(TEXT("还要卸 %d U  ·  %d 个货位"),Pending,Bays):', 'F3 卸货进度行'),
         (WB, 'return FString::Printf(TEXT("在船   %d / %d U"),Units,UI.Capacity);},22)];', 'F3 在船行'),
         (RT + 'Private/WayfarerCargo.cpp', 'const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};', '货位容量'),
         (RT + 'Private/WayfarerCargo.cpp', 'for(int32 B:{0,1,3,2,4})', '装舱顺序 货位 1、2、4、3、5'),
         (RT + 'Private/WayfarerHoldPlan298.h', 'Text(645,337,FString::Printf(TEXT("%d U"),Received),22,Ink);', '收货区 U 数'),
         (WB, 'Line(Mid,JustPaid?TEXT("最近结算"):Industrial?TEXT("首趟工业运输"):TEXT("本期账本"),30);', '账本标题「最近结算」'),
         (WB, 'Row298(Right,TEXT("当前余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);', '账本当前余额'),
         (WB, 'Disclosure(Mid,TEXT("paid-freight"),S(Bill,"id")+TEXT(" 结算单"),FString::Join(Lines,TEXT("\\n")));', '结算单折叠行'),
         (WB, 'if(Id==TEXT("factory")&&G.Flight.State.Dock!=TEXT("haven")&&!B(WFProcessing::Status(G.Session.Data()),"active"))continue;', '委托加工只在启明港'),
         (WB, 'if(Primary&&Enabled)BenchEnter=Act;', 'Enter 只认可用的主动作'),
         (RT + 'Private/WayfarerView.cpp', '{TEXT("next"),TEXT("查看新订单")}', '「查看新订单」')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
NJ, NR = EV + 'Emergency339/20261103-203814-663982/journey.json', EV + 'Emergency339/20261103-203814-663982/reopen.json'
nj, nr = json.load(open(rp(NJ), encoding='utf-8')), json.load(open(rp(NR), encoding='utf-8')); fs_ = nj['finalState']; sd = nj['metrics']['returnChoiceSeed']
V = SJ['voyage']
run['frames use the native voyage: 8 U (2 batches), starboard 0.6666 breached, credits 0 -> 1617, receipt 1687 / 70 / 1617, paid once, reopen passed'] = (
    sd['loaded'] == 2 and V['units'] == 8 and abs(sd['ship_drive']['starboard_drive']['capacity'] - 0.6666) < 1e-3 and sd['ship_drive']['starboard_drive']['breached']
    and sd['credits'] == 0 and fs_['credits'] == V['creditsAfter'] == 1617 and fs_['receipt']['gross'] == V['gross'] and fs_['receipt']['service'] == V['service']
    and fs_['receipt']['net'] == V['net'] and fs_['paid'] == [V['id']] and nj['passed'] and nr['passed'] and any(c['name'].startswith('settled campaign reopens') and c['passed'] for c in nr['checks']))
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'er-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
BH = GA + 'ART-UI-07-berth-handoff-v1/staging-p0/keyframes/'; SA = EV + 'ShippingAcceptance/'
EQUIV = [('8 石脊已停靠：F1 牌「交付并卸货」', [BH + '720/k04-berthed.png', BH + '1080/k04-berthed.png'], '同一控件；另一航次（Berth305 BR-002，远望站，24 U），读数不是本航次的'),
         ('8 石脊矿港已着陆（船外）', [SA + '20261102-175855-flight274-720-745a49b9/flight-29-09-on.png', SA + '20261102-190525-flight274-1080-33a9d6cc/flight-29-09-on.png'],
          '同一委托 mine_food 的实拍；build 274 落坪即交付，+1180 CR 是加风险津贴前的数'),
         ('9–11 本航次一次结算、退出重进不再结算', [NJ, NR], 'Codex 原生实测，同一委托 BR-001；临停港为启明港')]
BASES = [(r, n, b['path'], b['sha256']) for r, d_ in SJ['bases'].items() for n, b in d_.items()]
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-emergency-return-main339-review.json',
                DOC + 'ArtContracts/ART-UI-11-yard-main339-review.json', DOC + 'ArtContracts/ART-UI-11-transit-main340-review.json', NJ, NR} | {p + '/SHA256SUMS.txt' for p in PKGS} | {b[2] for b in BASES} |
                {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')} |
                {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'} | {f_ for _, fl, _ in EQUIV for f_ in fl})
REUSE = {p: sha(os.path.normpath(os.path.join(W, p))) for p in REUSED}
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'reusedFrames': REUSE, 'citedFacts': FOUND, 'generator': 'm339r1_package.py'},
          open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cite = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
md = ['# 远望临停续运到石脊结算 · 字段与按钮映射（ART-UI-11 · staging-main339r1）', '',
      '依据：用户 2026-11-03 的要求（E339-01 在新目录修；远望临停续运做到石脊落坪、卸完 8 U 食品、结算和退出重进；全程用同一航次的货量、受损侧和账本；只补要做决定或看结果的画面），ArtRequests MAIN339「给 Claude」。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包（staging-main339 原样保留）。', '',
      '冻结前 ArtRequests 顶部已是 MAIN340。回执 `ART-UI-11-transit-main340-review.json` 接受 staging-main339：E339-01 关闭，无阻断；临停委托页和独立船坞演示档可沿用。它的取数边界与本包一致：830 CR、柜内 1 件只属于船坞演示档；食品航次的余额、8 U 和右推 67% 取自它自己的存档；120 / 260 CR 只是测试数值。MAIN340 的新任务（带伤再出航）不在本包内。', '',
      '可点入口 `emergency-sample.html`：截击结束 → 去向框 → 远望站（或启明港船坞）→ 交回手动 / 重新接管 → 停靠 → F2 在途委托 → 续运 → 石脊已停靠 → 交付并卸货 → 卸货中 → 卸完 → 卡外「退出重进」→ 账本。', '',
      '## 1 同一航次的数据', '', '| 项 | 值 | 画面 | 来源 |', '|---|---|---|---|',
      '| 委托 | BR-001 青禾至石脊食品直运，8 U（两批各 4 U） | 全程 | 原生 journey：`order_key mine_food`、`loaded 2` |',
      '| 货位 | 8 U 全在货位 1（8 / 8 U） | rs-unload-start | 装舱顺序 货位 1、2、4、3、5（%s），货位容量（%s） |' % (cite['装舱顺序 货位 1、2、4、3、5'], cite['货位容量']),
      '| 受损侧 | 右推进 0.6666、有破口、未临修 → 上限 170 | 每帧标签栏「限速」（彻修后消失） | 原生 `ship_drive.starboard_drive`；%s、%s |' % (cite['受损限速时标签栏写「限速」'], cite['上限 < 180 即受限']),
      '| 余额 | 截击后 0 CR → 结算后 1617 CR | rs-reload-ledger | 原生 `credits` 0 / 1617 |',
      '| 结算 | 报酬 1687、服务费 70、实收 1617，只记一次 | rs-unload-start、rs-unload-done、rs-reload-ledger | 原生 `receipt`、`paid [BR-001]`、reopen「settled campaign reopens without a second payment」 |', '',
      '船坞线按用户决定保持 A 线存档的「柜 1 / 2、830 CR」，受损侧同为右推进 67%。', '',
      '## 2 石脊这一段', '', '| 刻 | 画面 | 来源 | 主动作 | 存档变化 |', '|---|---|---|---|---|',
      '| 8 已停靠石脊矿港 | 无新画面（入口里是文字卡） | 等价交付 `k04-berthed`（第 4 节） | 交付并卸货（F1 牌，%s） | — |' % cite['交付地 F1 牌「交付并卸货」'],
      '| 9 交付后，卸货中 | `player/rs-unload-start` | **新**（底图：现装 F3 卸货实拍 c4-unload-1） | —（按钮暂不可用） | 一次结算 +1617 CR；交付成功后切到 F3（%s） |' % cite['交付成功后切到 F3 卸货'],
      '| 10 卸完 | `player/rs-unload-done` | **新**（底图 c4-unload-4） | 查看新订单（Enter） | 货舱 8 → 0 U，收货区 8 U |',
      '| 11 退出重进 | `player/rs-reload-ledger` | **新**（底图：现装 F2 账本实拍 c2-ledger） | — | 读回同一存档，不再结算 |', '',
      '- **rs-unload-start**：右栏「本次卸货」「空车取货」「还要卸 8 U　·　1 个货位」（%s），只列「● 货位 1　8 U」。货舱图货位 1「8 / 8 U」取货中，货位 2、4 为「0 / 8 U」，收货区 0 U；「在船　8 / 24 U」（%s）；提示「结算 +1617 CR · 卸货中」。' % (cite['F3 卸货进度行'], cite['F3 在船行']),
      '- **rs-unload-done**：右栏「装卸」「已归位」「已入库 8 U」「货位 1　8 U」；收货区「8 U」和 8 根入库短条（%s）；「在船　0 / 24 U」；提示「交付完成 · +1617 CR」；主动作「查看新订单」（%s），次动作「启航 C」。720p 的现装提示把「CR」折到第二行，照原样保留。' % (cite['收货区 U 数'], cite['「查看新订单」']),
      '- **rs-reload-ledger**：读档提示「已载入 · 石脊矿港 · 已停靠」；左栏「石脊矿港」，导航六行选中「账本 5」（没有委托加工，%s）；中栏「最近结算」（%s）：委托净收 1617 CR、售货损益 0 CR、维修支出 0 CR、已实现 1617 CR、「展开BR-001 结算单」（%s）；右栏现金：期间净变动 1617 CR、当前余额 1617 CR（%s）、当前在船成本 0 CR。' % (cite['委托加工只在启明港'], cite['账本标题「最近结算」'], cite['结算单折叠行'], cite['账本当前余额']),
      '- **限速**：右推进受损期间，所有工作台标签栏右侧都显示「限速」（%s，%s）。本轮把它补到远望站在途委托、石脊三帧和船坞彻修前的各帧；staging-main339 的 rw-transit 与船坞帧没有画，以本包为准。' % (cite['受损限速时标签栏写「限速」'], cite['标记跟在标签后']),
      '- 新画面都画在同一组现装实拍上：先在原位重建被替换的旧字（字体、字号、笔位逐项拟合，残差记在 `data/shiji.json`），再写本航次的数。货位 2 取自同一次连拍里它已清空的那一帧；货位 4 在那次连拍里从未清空，「0 / 8 U」由货位 2 的亮度蒙版平移过来。', '',
      '## 3 E339-01（缺价不能成交）', '',
      'E339-01 已由 MAIN340 回执在 staging-main339 上关闭。本包逻辑不变，入口复测仍通过（缺价时点击、Enter、重试都不成交，换件源与取消照常；0 算价、null 算缺；测试数值失败 → 原位重试 → 一笔流水，重复确认不再成交）。本轮只重画了画面：彻修前的各帧补上「限速」，取消报价页并入流程帧 `yh-cancel`。测试数值（工时 120、港供件 260）只在文件名 `yt-*`、本表和入口外框标明。', '',
      '## 4 已有等价交付与复用画面（路径与 SHA256）', '', '| 时刻 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl] + [
      '| 新画面的底图（%s，%s） | `%s` | `%s` | 现装实拍，只换本航次读数 |' % (n, r, p, h) for r, n, p, h in BASES] + [
      '| 入口按原路径读取的已冻结画面 | `%s` | `%s` | 复用 |' % (p, h) for p, h in sorted(REUSE.items())] + ['',
      '## 核对', '', '`er-check.json` %d 项全过：' % len(run),
      '- 船坞流程帧 %d 项（含「限速」只在彻修前出现）；远望站帧 %d 项；石脊三帧 %d 项（旧字原位重建 ≤ 2 px、残差 < 8；标签栏位置与「限速」预测 0 px；只改编辑过的控件；两档字串一致）。' % (YR['checks'], RW['checks'], RS['checks']),
      '- 浏览器 %d 项（两档）：每个状态的卡片、热区与画面逐像素相同；远望站 F2 → 续运 → 石脊已停靠（提前退出重进不结算）→ 交付并卸货结算一次 → 卸货中 Enter 无效 → 卸完 → 查看新订单 → 三次退出重进仍一次；E339-01 全部用例；按住 C / Enter / F2 只算一次。' % SH['checks'],
      '- 键盘两项不复现；%d 个冻结包逐字节完好；%d 处现装事实仍在源码中；原生回执与画面数值一致。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'transit-fields-r1.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN339 r1：远望临停续运到石脊结算（staging-main339r1）', '',
    '- `emergency-sample.html`：整段紧急返港的唯一可点入口，石脊段到退出重进为止。',
    '- `player/`：本轮 13 个画面 × 720p / 1080p，无标注：石脊 `rs-unload-start`、`rs-unload-done`、`rs-reload-ledger`；补上「限速」的 `rw-transit` 与船坞流程帧 `yh-*`、`yt-*`。',
    '- `m339r1-01-远望续运到石脊结算.png`：审阅板。`transit-fields-r1.md`：同航次数据、流程、字段与按钮映射、等价交付与复用画面的路径和哈希。',
    '- `data/`、`er-check.json`、`inputs.json`、`source-main339r1/`。', '', '没有改 Unreal、存档或任何冻结包；staging-main339 原样保留。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'transit-fields-r1.md': os.path.join(W, 'transit-fields-r1.md'), 'emergency-sample.html': os.path.join(W, 'emergency-sample.html'),
         'm339r1-01-远望续运到石脊结算.png': os.path.join(W, 'm339r1-01-远望续运到石脊结算.png'), 'er-check.json': os.path.join(W, 'er-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/yardflow.json': os.path.join(W, 'data', 'yardflow.json'), 'data/transit.json': os.path.join(W, 'data', 'transit.json'), 'data/shiji.json': os.path.join(W, 'data', 'shiji.json'),
         'data/sample-states.json': os.path.join(W, 'data', 'sample-states.json'), 'data/yr-check.json': os.path.join(W, 'yr-check.json'), 'data/rw-check.json': os.path.join(W, 'rw-check.json'),
         'data/rs-check.json': os.path.join(W, 'rs-check.json'), 'data/er-shots.json': os.path.join(W, 'shots', 'er-shots.json'), 'data/keys-main339r1.json': os.path.join(W, 'keys-main339r1.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main339r1/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main339r1 exists'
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
