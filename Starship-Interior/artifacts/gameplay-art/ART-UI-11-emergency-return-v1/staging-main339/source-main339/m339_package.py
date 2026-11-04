# ART-UI-11 MAIN339 (Claude, 2026-11-03): freezes staging-main339 -
#   (1) 启明港船坞读数改正: the 9 shipyard frames of p1 with only the side / output strings corrected (correction/), full-size diff maps
#       (diff/), the review board yr-01 and the frame-by-frame audit (data/audit.json);
#   (2) E339-01: shipyard flow frames where a missing price disables 确认彻修 (yh-*) and a complete test-value line (yt-*), player/;
#   (3) 远望站临停续运: the one new F2 moment (rw-transit, player/) in one clickable entry with the whole emergency return; 石脊 landing,
#       delivery, unloading, settlement and reload are cited existing deliveries (path + SHA256) and Codex's native run of the voyage.
# Refuses if a check fails or staging-main339 exists. Usage: python m339_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main339'); SRC = os.path.join(K, 'source-main339'); PKG = os.path.join(K, 'staging-main339')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
YR, RW, SH, KY = J('yr-check.json'), J('rw-check.json'), J('shots', 'er-shots.json'), J('keys-main339.json')
YF, AU, TR = J('data', 'yardflow.json'), J('data', 'audit.json'), J('data', 'transit.json')
run = {'shipyard correction + E339-01 frame build (%d) passed' % YR['checks']: YR['passed'], '远望站 transit frame build (%d) passed' % RW['checks']: RW['passed'],
       'browser checks (%d) passed, no page errors' % SH['checks']: SH['passed']}
run['ArtRequests top is MAIN339'] = 'MAIN339' in [l for l in open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## MAIN')][0]
run['keyboard fixes still hold on this entry (hold C, Tab / Enter, 720p and 1080p)'] = not any(v['reproduced'] for v in KY['cases'].values())
eq = {}
for key, v in SH['shots'].items():
    if v['img'] is None: continue                                                   # the simulated 石脊 card has no frame
    shot = np.asarray(Image.open(os.path.join(W, 'shots', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
PLAYER = sorted(os.listdir(os.path.join(W, 'player'))); CORR = sorted(os.listdir(os.path.join(W, 'correction'))); DIFF = sorted(os.listdir(os.path.join(W, 'diff')))
YRN = ('own', 'nokit', 'short', 'port', 'cancel', 'fail-own', 'fail-port', 'done-own', 'done-port')
run['player/ = rw-transit + yh-own / yh-port + 6 yt states, x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in ('rw-transit', 'yh-own', 'yh-port', 'yt-own', 'yt-port', 'yt-fail-own',
                                                                                                                  'yt-fail-port', 'yt-done-own', 'yt-done-port') for r_ in ('720', '1080'))
run['correction/ and diff/ = the 9 p1 shipyard frames x 2'] = CORR == sorted('yr-%s-%s.png' % (f_, r_) for f_ in YRN for r_ in ('720', '1080')) and DIFF == sorted('yr-%s-diff-%s.png' % (f_, r_) for f_ in YRN for r_ in ('720', '1080'))
run['audit: every corrected frame reads 右 and 受损 67% (or repaired), locker and balance unchanged'] = len(AU['frames']) == 9 and all(
    f['after']['side'] == '右' and f['after']['output'] in ('受损 67%', '正常') and f['after']['kits'] == f['before']['kits'] and f['after']['balance'] == f['before']['balance'] for f in AU['frames'])
PKGS = {GA + 'ART-UI-10-damaged-return-v1/staging-yardquote': '8c521b0f', U11 + 'staging-p0': 'fe64b57f', U11 + 'staging-p0r1': 'c831c71f', U11 + 'staging-p0r2': 'bc8f4de9',
        U11 + 'staging-p1': '9f210ac9', GA + 'ART-UI-04-first-interception-v1/staging-p0r2': 'a89f176d', GA + 'ART-UI-07-berth-handoff-v1/staging-p0': '',
        GA + 'ART-UI-07-post-delivery-v1/staging-main313': ''}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
WB = RT + 'Private/WayfarerWorkbench298.inl'
CITES = [(WB, 'Line(Mid,TEXT("委托"),30);Row298(Mid,TEXT("可选委托"),TEXT("货量 / 上限 CR"));', '委托页标题与列表表头'),
         (WB, 'Line(Detail,TEXT("已接单"),22);', '在途时右栏现写「已接单」'),
         (WB, 'else BenchAction(TEXT("order:work"),TEXT("看装货   F3"),[this](){Switch298(EBench::Work);},true,true);', '在途时主动作现为「看装货 F3」'),
         (WB, 'if(Id==TEXT("factory")&&G.Flight.State.Dock!=TEXT("haven")&&!B(WFProcessing::Status(G.Session.Data()),"active"))continue;', '委托加工只在启明港出现'),
         (WB, 'if(Key==EKeys::C){if(!Repeat&&(Bench==EBench::Helm||Bench==EBench::Work))Depart298();return true;}', 'F2 上 C 不起航'),
         (WB, 'if(Primary&&Enabled)BenchEnter=Act;', 'Enter 只认可用的主动作'),
         (WB, 'if(!Repeat&&BenchEnter){auto Act=BenchEnter;Act();}', 'Enter 触发工作台主动作'),
         (WB, 'BenchButton(TEXT("travel"),UI.Docked?(Ready?TEXT("启航   C"):TEXT("待启航   C"))', 'F1 牌起航按钮'),
         (WB, 'BenchButton(TEXT("helm:deliver"),ShowDeliveryRetry()?TEXT("重试交付"):TEXT("交付并卸货")', '交付地 F1 牌「交付并卸货」'),
         (WB, 'Stat(TEXT("交付地"),[this](){return UI.ContractDestination;});', '改航途中 F1 牌另列交付地'),
         (RT + 'Private/WayfarerSession.cpp', 'M(D,"voyage")->RemoveField(TEXT("diversion"));', '停靠改航港时清除 diversion'),
         (RT + 'Private/WayfarerSession.cpp', 'return Failure(TEXT("保存失败，本次操作未生效。"));', '写盘失败不改状态'),
         (RT + 'Private/WayfarerSessionStellar.cpp', 'return Commit(D,TEXT("改航至")+WFEconomy::PortName(PortId)).Ok;', '改航写日志「改航至」'),
         (RT + 'Private/WayfarerFreightSecurity.cpp', '{"premium",C.Gross*Pct/100}', '风险津贴 = 报酬 × 档位比例'),
         (RT + 'Private/WayfarerFreightSecurity.cpp', 'if(Exposure==2)return Valuable?TEXT("无人区，高值货物"):TEXT("航线经过无人区");', '风险原因文案'),
         (RT + 'Private/WayfarerCatalog.cpp', '{TEXT("mine_food"),TEXT("青禾至石脊食品直运")', '委托 mine_food'),
         (RT + 'Private/WayfarerView.cpp', '{TEXT("next"),TEXT("查看新订单")}', '结算后主动作「查看新订单」'),
         (RT + 'Private/WayfarerDriveDamage.cpp', '{"capacity",1.},{"breached",false},{"patched",false}', '每侧字段 capacity / breached / patched')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
NJ, NR = EV + 'Emergency339/20261103-203814-663982/journey.json', EV + 'Emergency339/20261103-203814-663982/reopen.json'   # newest run: also records the state at the return choice
NJ0 = EV + 'Emergency339/20261103-202612-743162/journey.json'                                                                  # the run the MAIN339 receipt cites
nj, nr = json.load(open(rp(NJ), encoding='utf-8')), json.load(open(rp(NR), encoding='utf-8'))
fs_ = nj['finalState']; sd = nj['metrics']['returnChoiceSeed']
run['native run of the voyage: right drive 0.6666 breached unpatched, receipt 1687 / 70 / 1617 paid once, reopen passed'] = (
    abs(sd['ship_drive']['starboard_drive']['capacity'] - 0.6666) < 1e-3 and sd['ship_drive']['starboard_drive']['breached'] and not sd['ship_drive']['starboard_drive']['patched']
    and fs_['receipt']['gross'] == 1687 and fs_['receipt']['service'] == 70 and fs_['receipt']['net'] == 1617 == TR['contract']['net'] and fs_['paid'] == ['BR-001'] and nj['passed'] and nr['passed'])
run['locker / credits of the native voyage recorded (repair_kits field absent = 0, credits 0 before settlement)'] = 'repair_kits' not in sd['economy'] and sd['credits'] == 0
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'er-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- existing equivalents (path + SHA256)
P0P = U11 + 'staging-p0/player/'; BH = GA + 'ART-UI-07-berth-handoff-v1/staging-p0/keyframes/'; PD = GA + 'ART-UI-07-post-delivery-v1/staging-main313/keyframes/'
SA = EV + 'ShippingAcceptance/'
EQUIV = [('6 停靠远望站，F1 牌「启航 C」', [P0P + 'k6-docked-720.png', P0P + 'k6-docked-1080.png'], '本航次（ART-UI-11 p0）'),
         ('7 离港，导航目的地石脊矿港', [P0P + 'k7-contract-720.png', P0P + 'k7-contract-1080.png'], '本航次（ART-UI-11 p0）'),
         ('8 石脊矿港已着陆', [SA + '20261102-175855-flight274-720-745a49b9/flight-29-09-on.png', SA + '20261102-190525-flight274-1080-33a9d6cc/flight-29-09-on.png'],
          '同一委托 mine_food 的实拍；build 274 落坪即交付，提示 +1180 CR 是加风险津贴前的数，本航次结算 1617 CR'),
         ('8 交付地 F1 牌「交付并卸货」', [BH + '720/k04-berthed.png', BH + '1080/k04-berthed.png'], '同一控件（Berth305 BR-002，远望站）'),
         ('8 F3 卸货：首车取货、入库', [BH + '720/k06-delivered-fetch.png', BH + '1080/k06-delivered-fetch.png', BH + '720/k08-first-received.png', BH + '1080/k08-first-received.png'], '同一流程（BR-002）'),
         ('8 结算后：委托页「已结算净收入」+「查看新订单」、账本', [PD + '720/k02-orders-settled.png', PD + '1080/k02-orders-settled.png', PD + '720/k01-ledger-settled.png', PD + '1080/k01-ledger-settled.png'], '同一页面（另一委托）'),
         ('8–9 本航次一次结算、退出重进不再结算', [NJ, NR], 'Codex 原生实测，同一委托 BR-001；临停港为启明港，回执 1687 / 70 / 1617')]
for _, files_, _ in EQUIV:
    for f_ in files_: assert os.path.exists(rp(f_)), f_
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-emergency-return-main339-review.json',
                DOC + 'ArtContracts/ART-UI-11-yard-main339-review.json', EV + 'Emergency339/yard-counterexamples.json', NJ, NR, NJ0} | {p + '/SHA256SUMS.txt' for p in PKGS} |
                {YF['bases'][r]['path'].replace('\\', '/').split('游戏/')[-1] for r in YF['bases']} |
                {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')} |
                {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'} | {f_ for _, fl, _ in EQUIV for f_ in fl})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'm339_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cite = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
S_ = lambda st: '%s %s · 柜 %s · 余额 %s · 「%s」' % (st['side'] + '推进', st['output'], st['kits'], st['balance'] if not isinstance(st['balance'], str) else '留空', st['title'])
md = ['# 远望临停续运、船坞缺价与读数改正 · 字段与按钮映射（ART-UI-11 · staging-main339）', '',
      '依据：用户 2026-11-03 的要求（核对启明船坞读数；远望临停后从靠港台看出货在船上，一键续运到石脊结算），ArtRequests MAIN339「给 Claude」，回执 `ART-UI-11-yard-main339-review.json`（E339-01）与 `ART-UI-11-emergency-return-main339-review.json`。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。', '',
      '可点入口 `emergency-sample.html`：整段紧急返港，含去向框、交回手动 / 重新接管、远望站停靠 → F2 在途委托 → 续运 → 石脊结算（模拟卡）→ 退出重进，以及启明港船坞（价格未定 / 测试数值两档）。', '',
      '## 1 启明港船坞：进港读数逐帧核对与改正', '',
      '本航次进港时的实情（Codex 原生 `Emergency339` journey，Drive336 档）：右推进 `capacity 0.6666`、`breached`、未临修 → 检测写「右推进机组　受损 67%」「右推进舱装甲　破口」。p1 的 9 张船坞图沿用 UI-10 A 线存档（左推进限功 69%，B 线受损 39%），侧别和出力都与本航次不符。',
      '', '| 改正图 | 原图（p1 引用 / 补画） | 原读数 | 改正后 | 只改了这些字串 |', '|---|---|---|---|---|'] + [
      '| `correction/%s` | `%s` | %s | %s | %s |' % (f['p1r1'], f['p1Path'].split('/')[-1].replace('-1080.png', ''), S_(f['before']), S_(f['after']), '；'.join('%s → %s' % (a, b) for a, b in f['changed'])) for f in AU['frames']] + [
      '', '- 改动像素全部落在改动字串的字框内（逐帧全尺寸差异图 `diff/`，审阅板 `yr-01-读数改正.png`）；先把 p1 的每张图用同一套控件逐字节重建，再只换字串。',
      '- **柜内件数**在流程内前后一致：进港 1 / 2 → 自备件报价「柜内 1 → 0」→ 完成 0 / 2（港供件完成仍 1 / 2）。余额、报价行、按钮和失败原因不动。',
      '- **需要定夺**：同一航次的原生存档没有 `repair_kits`（柜内 0 件），截击后余额 0 CR。船坞线按要求只改受影响的读数，仍是 A 线存档的「柜 1 / 2、830 CR」。若要整条线都用本航次数据，进港应是「柜 0 / 2、余额 0 CR」：只有港供件可选，在石脊结算前一直余额不足。', '',
      '## 2 E339-01：缺价时不能成交', '',
      '| 状态 | 画面 | 主动作 | 点击 / Enter / 重试 | 存档变化 |', '|---|---|---|---|---|',
      '| 自备件报价，工时未报价 | `player/yh-own` | 无（「确认彻修」置灰） | 都不成交；旁边写「工时还没有报价，暂不能彻修。」 | 无 |',
      '| 港供件报价，港供件和工时未报价 | `player/yh-port` | 无（置灰） | 都不成交；「港供件和工时还没有报价，暂不能彻修。」 | 无 |',
      '| 取消报价 | `correction/yr-cancel` | 查看报价 | — | 无 |',
      '| 完整报价（测试数值） | `player/yt-own` / `yt-port` | 确认彻修 | 一次写盘 | 见下 |',
      '| 写盘失败（测试数值） | `player/yt-fail-own` / `yt-fail-port` | 重试彻修（原位） | 同一 `quote_id` 重试 | 无 |',
      '| 完成（测试数值） | `player/yt-done-own` / `yt-done-port` | — | 再按不再成交 | 自备件：柜 1 → 0，余额 830 → 710；港供件：柜不动，余额 830 → 450；各一笔 `yard_repair` |', '',
      '- **完整**：每个必需价格都是数。`0` 是明确的零价，可以成交；缺值（`null`）不是零价，确认置灰。现装工作台只给可用的主动作挂 Enter（%s），置灰的确认因此 Enter 无效；鼠标点在置灰按钮上也不提交。' % cite['Enter 只认可用的主动作'],
      '- 缺价时「改用另一种件」和「取消报价」照常；写盘失败后若报价变得不全，「重试彻修」也一并置灰（入口里切回「价格未定」可复现）。',
      '- **测试数值**只为验证成交：工时 120 CR、港供件 260 CR、A 线余额 830 CR。文件名 `yt-*`、本表和入口外框都标明是测试值；玩家图内不写。真实价格未定前，接入仍按「价格未定」一档。', '',
      '## 3 远望站临停 → 石脊结算', '',
      '| 刻 | 画面 | 来源 | 主动作 | 存档变化 |', '|---|---|---|---|---|',
      '| 6 停靠远望站 | `k6-docked` | 引用 staging-p0 | 启航 C；F2 打开靠港台 | 停靠时 `voyage.diversion` 清除（%s） |' % cite['停靠改航港时清除 diversion'],
      '| 6b 靠港台 · 委托 2 | `player/rw-transit` | **新** | 续运至石脊矿港（Enter、鼠标） | 无（离港才写盘） |',
      '| 7 离港 | `k7-contract` | 引用 staging-p0 | — | 现装 Depart298，同 F1「启航 C」 |',
      '| 8 石脊落坪、交付并卸货、卸货、结算 | 已有交付，见第 4 节 | 引用 | 交付并卸货 → 查看新订单 | 结算一次：+1617 CR，货舱 8 → 0 U |',
      '| 9 退出重进 | 同上 | Codex 原生 reopen | — | 读回已结算，不再结算 |', '',
      '**靠港台 · 在途委托（rw-transit）** 复用现装委托页控件：',
      '- 左栏「远望站」，导航六行，选中「委托 2」。委托加工只在启明港出现（%s），所以没有第七行。' % cite['委托加工只在启明港出现'],
      '- 中栏「委托」，表头「可选委托　货量 / 上限 CR」改为「在途委托」（现装 %s），只列这一单「Ⅲ　青禾至石脊食品直运」，选中态。只有一行时列表没有比较价值，货量和净收入上限只在右栏写一次（列表与右栏同屏，见《文案必读》）。' % cite['委托页标题与列表表头'],
      '- 右栏是现装委托详情：去向石脊矿港、货量 8 U、储运常温、航线风险「Ⅲ 高危」和一行原因「航线经过无人区，报酬含 437 CR 风险津贴。」（%s、%s）、报酬 1687 CR、服务费 -70 CR、净收入上限 1617 CR。数值取同一委托 BR-001，与原生回执一致。' % (cite['风险原因文案'], cite['风险津贴 = 报酬 × 档位比例']),
      '- 现装在途时右栏写「已接单」（%s），主动作「看装货 F3」（%s）；临停港没有可卸的货，所以换成一行「货物仍在船上，未交付」和唯一主动作「续运至石脊矿港」。' % (cite['在途时右栏现写「已接单」'], cite['在途时主动作现为「看装货 F3」']),
      '- 「续运至石脊矿港」与 F1 牌「启航 C」是同一动作（%s）。F2 上 C 不起航（%s），所以按钮不写 C，用 Enter 或鼠标。' % (cite['F1 牌起航按钮'], cite['F2 上 C 不起航']), '',
      '### 缺失的工程字段与规则', '',
      '1. **在途判定**：已装货未交付（`stage = rendezvous`、货在舱内），且停靠港 ≠ 合同交付地。原生实测的临停港是启明港，远望站支线同理；规则对任何非交付地停靠都适用。',
      '2. **F2 默认页**：满足在途判定时，F2 默认打开「委托 2」。在有船坞的港，推进受损仍优先「船坞 7」，委托页照样可按 2 打开。',
      '3. **委托页在途态**：表头写「在途委托」，列表只列这一单、不带数值（在途时预览固定为当前委托，其他行点不动）。右栏「已接单」换为「货物仍在船上，未交付」。主动作 `order:resume`，文案「续运至〈交付地名〉」，执行现装 Depart298；可用条件与 F1 起航相同，未就绪时置灰并写原因，写盘失败沿用现装「重试保存」。',
      '4. **石脊一段不新增字段**：交付地 F1 牌「交付并卸货」（%s）、F3 卸货、结算后「查看新订单」（%s）均为现装。同一委托只结算一次，读档不再结算（Codex 原生 reopen 已过）。' % (cite['交付地 F1 牌「交付并卸货」'], cite['结算后主动作「查看新订单」']), '',
      '## 4 已有等价交付（路径与 SHA256）', '', '| 时刻 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl] + ['',
      '## 核对', '', '`er-check.json` %d 项全过：' % len(run),
      '- 船坞出帧 %d 项：p1 的 9 张图逐字节重建；改动只在改动字串的框内；流程帧修改框外与实拍相同；两档控件一致；玩家图无说明词。' % YR['checks'],
      '- 远望站出帧 %d 项：实拍左栏标题与导航行重建偏差 ≤ 2 px；只改编辑过的控件；文字不出栏；单一主动作；启明港载入提示已去掉。' % RW['checks'],
      '- 浏览器 %d 项（两档）：每个状态的卡片、热区与画面；缺价时点击、Enter、重试都不成交，换件源与取消照常；0 是价、null 不是；测试数值失败 → 重试 → 只成交一次；按住 Enter 只提交一次；远望站 F2 → 续运 → 石脊结算一次 → 两次退出重进仍一次；按住 F2 只切一次；去向框与键盘修复沿用。' % SH['checks'],
      '- 键盘两项（长按 C、Tab / Enter 焦点）在本入口复测不复现；每张卡片与所用画面逐像素相同；%d 个冻结包逐字节完好；%d 处现装事实仍在源码中。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'transit-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN339：读数改正、船坞缺价保护、远望临停续运（staging-main339）', '',
    '- `emergency-sample.html`：整段紧急返港的唯一可点入口。', '- `player/`：新画面 × 720p / 1080p，无标注：远望站靠港台在途委托 `rw-transit`；缺价置灰 `yh-*`；测试数值成交线 `yt-*`。',
    '- `correction/`：p1 的 9 张船坞图只改侧别和出力；`diff/`：逐帧全尺寸差异图（洋红 = 改动像素，框 = 改动字串）；`yr-01-读数改正.png`：前后对照板。',
    '- `m339-01-远望续运与船坞缺价.png`：审阅板。`transit-fields.md`：核对表、流程、字段与按钮映射、缺失的工程字段、已有等价交付的路径与哈希。',
    '- `data/`、`er-check.json`、`inputs.json`、`source-main339/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'transit-fields.md': os.path.join(W, 'transit-fields.md'), 'emergency-sample.html': os.path.join(W, 'emergency-sample.html'),
         'yr-01-读数改正.png': os.path.join(W, 'yr-01-读数改正.png'), 'm339-01-远望续运与船坞缺价.png': os.path.join(W, 'm339-01-远望续运与船坞缺价.png'),
         'er-check.json': os.path.join(W, 'er-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/yardflow.json': os.path.join(W, 'data', 'yardflow.json'), 'data/audit.json': os.path.join(W, 'data', 'audit.json'), 'data/transit.json': os.path.join(W, 'data', 'transit.json'),
         'data/sample-states.json': os.path.join(W, 'data', 'sample-states.json'), 'data/yr-check.json': os.path.join(W, 'yr-check.json'), 'data/rw-check.json': os.path.join(W, 'rw-check.json'),
         'data/er-shots.json': os.path.join(W, 'shots', 'er-shots.json'), 'data/keys-main339.json': os.path.join(W, 'keys-main339.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in CORR: files['correction/' + n] = os.path.join(W, 'correction', n)
for n in DIFF: files['diff/' + n] = os.path.join(W, 'diff', n)
for n in sorted(os.listdir(SRC)): files['source-main339/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main339 exists'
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
