# ART-UI-11 MAIN340 · 带伤再出航 (Claude, 2026-11-03): freezes staging-main340 - the F2 委托 decision at 青禾地表港 for the same high-risk
# contract under 受损 / 临修 / 彻修 (+ the Ⅰ contrast), one clickable entry, the field map with sources, checks at 720p and 1080p.
# Refuses if a check fails or the package exists. Usage: python rd_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main340'); SRC = os.path.join(K, 'source-main340'); PKG = os.path.join(K, 'staging-main340')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
RD, SH, R = J('rd-check.json'), J('shots', 'rd-shots.json'), J('data', 'redepart.json')
run = {'decision frames (%d) passed' % RD['checks']: RD['passed'], 'browser checks (%d) passed, no page errors' % SH['checks']: SH['passed']}
run['ArtRequests top is MAIN340 (read before freezing)'] = 'MAIN340' in [l for l in open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## MAIN')][0]
eq = {}
for key, v in SH['shots'].items():
    shot = np.asarray(Image.open(os.path.join(W, 'shots', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.join(W, v['img'])).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame pixel for pixel (%d cards)' % len(eq)] = len(eq) == 12 and all(v == 0 for v in eq.values())
FR = list(R['frames']); PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = the 6 decision frames x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in FR for r_ in ('720', '1080'))
PKGS = {U11 + 'staging-main339r1': '87af707a', U11 + 'staging-main339': 'ce7ae590', GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0': '', GA + 'ART-UI-09-route-choice-v1/staging-p0': 'da6db7c2'}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
WB = RT + 'Private/WayfarerWorkbench298.inl'; FS = RT + 'Private/WayfarerFreightSecurity.cpp'; SE = RT + 'Private/WayfarerSession.cpp'
CITES = [(RT + 'Private/WayfarerGameplay.cpp', 'float(180.*FMath::Lerp(2./3.,1.,Health)));', '航速上限 = 180 × lerp(2/3, 1, 两侧均值)'),
         (WB, 'if(UI.Limited&&!ShowDeliveryRetry())return TEXT("限速");', '受限时标签栏「限速」'),
         (RT + 'Private/WayfarerInterface225.cpp', 'R.Limited=R.Limit<180||F.SaveFailed||G.EmergencyLighting()||Bypass||Deferred;', '上限 < 180 即受限'),
         (RT + 'Private/WayfarerDriveDamage.cpp', 'Set(Side,"capacity",FMath::Max(0.,N(Side,"capacity")-Hit.LostOutput));', '中弹损失随命中几何，不是定值'),
         (RT + 'Private/WayfarerPursuit.cpp', 'Motors.Port=FMath::Lerp(Job.DamagedOutput,1.,.5);', '临修恢复一半损失'),
         (FS, 'const int Tier=1+FMath::Min(2,L.Exposure+ValuePoints);', '风险档位'),
         (FS, '{"premium",C.Gross*Pct/100},{"chance",Tier==3?100:(Tier==2?35:0)}', '津贴与截击概率'),
         (FS, 'if(Exposure==2)return Valuable?TEXT("无人区，高值货物"):TEXT("航线经过无人区");', '风险原因文案'),
         (SE, 'else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)Reason=TEXT("请到")+WFEconomy::PortName(C->FixedOrigin)+TEXT("接取这份委托。");', '食品合同只能在青禾接取'),
         (SE, 'if(!Locked&&!B(M(State,"voyage"),"legacy")&&I(Risk,"premium")>0){Set(Bill,"gross",I(Bill,"gross")+I(Risk,"premium"));', '报价加津贴'),
         (WB, 'Row298(Detail,TEXT("航线风险"),WFSecurity::Grade(Risk));', '委托详情「航线风险」行'),
         (WB, 'BenchAction(TEXT("act:accept"),ActionName(TEXT("accept")),[this](){', '接单主动作'),
         (RT + 'Private/WayfarerView.cpp', '{TEXT("accept"),TEXT("接取委托")}', '「接取委托」'),
         (RT + 'Private/WayfarerClientHUD.cpp', 'TEXT("柜内无抢修包")', '现装用语「柜内无抢修包」'),
         (RT + 'Private/WayfarerMining.cpp', 'if(Id==TEXT("mine_food")&&I(N,"food")>8)return TEXT("矿场食品库空余容量不足8U；待生产消耗后再接食品。");', '食品合同的既有接单条件'),
         (RT + 'Private/WayfarerCatalog.cpp', '{TEXT("mine_food"),TEXT("青禾至石脊食品直运")', '委托 mine_food'),
         (RT + 'Private/WayfarerCatalog.cpp', '{TEXT("surface_return"),TEXT("青禾收成运输")', '委托 surface_return')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
NJ = EV + 'Emergency339/20261103-203814-663982/journey.json'; FP = EV + 'FieldPatch337/20261103-191223-409063/journey.json'
OFFER = EV + 'ShippingAcceptance/20261102-235337-playable273-encounter720-f3153328/intercept-offer.png'
nj, fp = json.load(open(rp(NJ), encoding='utf-8')), json.load(open(rp(FP), encoding='utf-8'))
sd = nj['metrics']['returnChoiceSeed']; ff = fp['finalState']
run['受损 = native food voyage (0.6666, breached, not patched, no repair_kits); 临修 = FieldPatch337 (0.8333 patched, repair_kits 0 after kit_install)'] = (
    abs(sd['ship_drive']['starboard_drive']['capacity'] - R['ship']['damaged']['cap']) < 1e-9 and sd['ship_drive']['starboard_drive']['breached'] and not sd['ship_drive']['starboard_drive']['patched']
    and 'repair_kits' not in sd['economy'] and R['ship']['damaged']['kits'] == 0
    and abs(ff['ship_drive']['starboard_drive']['capacity'] - R['ship']['patched']['cap']) < 1e-9 and ff['ship_drive']['starboard_drive']['patched'] and ff['economy']['repair_kits'] == 0
    and any(l['kind'] == 'kit_install' for l in ff['economy']['ledger']) and R['ship']['patched']['kits'] == 0)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'rd-pack-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
EQUIV = [('接单前可做：推进舱临修（换件、接通旁路）', [GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0/player/pod-F%d-%s.png' % (i, r) for i in (1, 2, 3) for r in ('720', '1080')], '现装临修流程的样板画面'),
         ('接单前可做：启明港彻修', [U11 + 'staging-main339r1/player/yt-done-own-720.png', U11 + 'staging-main339r1/player/yt-done-own-1080.png'], '船坞演示档（830 CR、柜 1 件，与本航次分开取数）'),
         ('接单前可做：补给买抢修包', [EV + 'ShippingAcceptance/20261103-160117-playable273-supply1080-bb6ec164/supply-counter.png', EV + 'ShippingAcceptance/20261103-160753-playable273-supply720-e98f4cce/supply-counter.png'], '启明港补给页实拍；青禾是否有售取决于当地配件供应，没有画'),
         ('接取委托之后：已接单', [GA + 'ART-UI-09-route-choice-v1/staging-p0/frames/720/s03-precision-accepted.png', GA + 'ART-UI-09-route-choice-v1/staging-p0/frames/1080/s03-precision-accepted.png'], 'Ⅲ 委托接单后的委托页'),
         ('委托列表取数核对', [OFFER], '现装委托页实拍（启明港）：固定航线各单的报价与本包一致')]
for _, fl, _ in EQUIV:
    for f_ in fl: assert os.path.exists(rp(f_)), f_
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-transit-main340-review.json', NJ, FP}
                | {p + '/SHA256SUMS.txt' for p in PKGS} | {v['path'].replace('\\', '/').split('游戏/')[-1] for v in R['bases'].values()}
                | {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')}
                | {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'} | {f_ for _, fl, _ in EQUIV for f_ in fl})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'rd_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cite = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
S = R['ship']; TN = {1: 'Ⅰ', 2: 'Ⅱ', 3: 'Ⅲ', None: '—'}
md = ['# 带伤再出航 · 字段与出处（ART-UI-11 · staging-main340）', '',
      '依据：ArtRequests MAIN340「给 Claude」与回执 `ART-UI-11-transit-main340-review.json`（staging-main339 已收，E339-01 关闭；830 CR 与柜内 1 件只属于船坞演示档，食品航次按它自己的存档取数）。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。', '',
      '可点入口 `redepart-sample.html`：卡外切换三种存档（受损 / 临修 / 彻修），卡内点委托行或「接取委托」，Enter 即主动作。', '',
      '## 1 玩家此刻要决定什么', '',
      '在青禾地表港 F2「委托 2」，要不要现在接下同一份Ⅲ委托「青禾至石脊食品直运」。这份委托只能在青禾接取（%s）。Ⅲ 航线截击概率 100%%（%s）；推进中弹后损失多少取决于命中几何，没有定值（%s），所以画面只给现状，不预测损失。' % (cite['食品合同只能在青禾接取'], cite['津贴与截击概率'], cite['中弹损失随命中几何，不是定值']), '',
      '## 2 三种状态（推力、柜内件数、委托风险取自同一份状态）', '', '| 状态 | 右推进可用度 | 读数 | 航速上限 | 柜内 | 标签栏 | 右栏新增 | 存档来源 |', '|---|---|---|---|---|---|---|---|'] + [
      '| %s | %.4f | %s | %d m/s | %d / 2 | %s | %s | %s |' % (n, S[k]['cap'], S[k]['reading'] or '正常（不显示）', S[k]['limit'], S[k]['kits'], '限速' if S[k]['limited'] else '—', '两行 + 一句' if S[k]['limited'] else '无', src)
      for k, n, src in (('damaged', '受损', '食品航次原生存档（Emergency339 journey，未临修，无 `repair_kits`）'), ('patched', '临修', 'FieldPatch337 journey：买 1 件、装上（`kit_install`），柜内回到 0'),
                        ('repaired', '彻修', '船坞港供件彻修：`capacity 1`，破口与临修标记清除，柜不动；价格未定'))] + ['',
      '- 航速上限按现装公式（%s）：受损 170、临修 175、彻修 180 m/s。上限 < 180 即受限（%s），标签栏显示「限速」（%s）。临修恢复一半损失（%s）。' % (cite['航速上限 = 180 × lerp(2/3, 1, 两侧均值)'], cite['上限 < 180 即受限'], cite['受限时标签栏「限速」'], cite['临修恢复一半损失']),
      '- 委托风险三种状态相同：Ⅲ 高危，津贴 437 CR，报酬 1687、服务费 -70、净收入上限 1617 CR（与原生回执一致）。伤情不改档位，也不加接单条件。', '',
      '## 3 右栏只在伤情影响这次选择时加行', '',
      '条件：推进受限（上限 < 180），且所选委托有截击风险（Ⅱ 或 Ⅲ）。满足时，在「航线风险」和原因行之后加：', '',
      '| 行 | 文案 | 取数 |', '|---|---|---|',
      '| 推进 | 「右推进　受损 67%　上限 170 m/s」（临修为「限功 83%　上限 175 m/s」），红字 | 每个受损侧一行 `ship_drive.<侧>`：未临修写「受损 N%」，临修后写「限功 N%」；行末附整船航速上限 |',
      '| 备件柜 | 「备件柜　0 / 2」 | `economy.repair_kits`（加上已领用的一件）/ 柜容量 |',
      '| 一句 | 「柜内无抢修包，途中再中弹无法临修。」 | 柜内和手中都没有抢修包时才出；用现装用语「柜内无抢修包」（%s） |' % cite['现装用语「柜内无抢修包」'], '',
      '- 不满足时页面照现装：彻修后（不受限）不加；Ⅰ 委托（如「青禾收成运输」去启明港，无截击）在受损时也不加（rd-damaged-low）。',
      '- 「接取委托」照现装（%s、%s），伤情不置灰、不加确认。既有条件照用：例如石脊食品库余量不足 8 U 时，右栏照现装写原因（%s），与伤情无关；本样板假定库有余量。' % (cite['接单主动作'], cite['「接取委托」'], cite['食品合同的既有接单条件']),
      '- 同一事实只出现一处：推进和柜内只在委托详情里写，标签栏的「限速」是现装状态标记；不重复解释规则，不写价格（彻修价、抢修包价未定）。', '',
      '## 4 委托列表（青禾地表港，F1 航线已选石脊矿港）', '',
      '按现装运价算（档位 %s，津贴 %s，报价加津贴 %s）。不设固定去向的委托按所选航线（石脊）报价，所以多为 Ⅲ。' % (cite['风险档位'], cite['津贴与截击概率'], cite['报价加津贴']), '',
      '| 委托 | 货量 | 去向 | 档位 | 津贴 | 净收入上限 |', '|---|---|---|---|---|---|'] + [
      '| %s | %d U | %s | %s | %d | %d |' % (o['name'], o['units'], o['dest'], TN[o['tier']], o['premium'], o['net']) for o in R['offers']] + ['',
      '核对：固定航线的 7 单与现装委托页实拍（启明港，第 5 节）逐单相同；「边境补给」到石脊 Ⅲ 1550 与 ART-UI-09 route-risk 样板相同。', '',
      '## 5 已有等价交付（路径与 SHA256）', '', '| 时刻 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl] + ['',
      '## 6 缺失的工程字段', '',
      '1. **委托详情的伤情行**：Orders299 在 `UI.Limited`（上限 < 180）且 `security.tier >= 2` 时，于原因行后加推进行（每个受损侧一行，读 `ship_drive.<侧>.{capacity, patched}`，行末附 `Flight.PropulsionLimit` 取整）与「备件柜」行（`repair_kits + kit_issued` / `KitCapacity`）。',
      '2. **提示句**：同一条件下，`repair_kits == 0` 且未领用时加一行「柜内无抢修包，途中再中弹无法临修。」。',
      '3. **不改接单**：`OrderOffer.acceptable` 与 `acceptReason` 不因伤情变化；主动作仍是「接取委托」。', '',
      '## 核对（720p 与 1080p）', '', '`rd-pack-check.json` %d 项全过：' % len(run),
      '- 出帧 %d 项：实拍重建与只改编辑过的控件；各栏文字不出栏；12 行列表在中栏内；右栏离按钮留有余量；「限速」只在受限时出现；新增行只在「受限且有截击风险」时出现；上限 170 / 175 / 180；食品委托报价等于原生回执；列表与实拍、route-risk 样板相符；两档字串一致；玩家图无说明词。' % RD['checks'],
      '- 浏览器 %d 项：6 个状态 × 两档的卡片与画面逐像素相同、热区就位；鼠标在食品委托与 Ⅰ 委托之间切换，切换存档保留所选行；Tab 顺序为两行再到「接取委托」，Enter 选行后焦点不丢；按住 Enter 只接单一次，重复接单不生效。' % SH['checks'],
      '- %d 个冻结包逐字节完好；%d 处现装事实仍在源码中；受损、临修两档读数与原生存档一致。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'redepart-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN340 带伤再出航（staging-main340）', '',
    '- `redepart-sample.html`：可点入口。青禾地表港 F2 委托页，同一份Ⅲ委托，右推进受损 / 临修 / 彻修三种存档。',
    '- `player/`：6 个决策帧 × 720p / 1080p，无标注（三种状态 × 食品直运，另配 Ⅰ 委托对照）。',
    '- `rd-01-带伤再出航.png`：审阅板。`redepart-fields.md`：决策、三种状态取数、新增行规则、委托列表算法、等价交付哈希、缺失字段、核对。',
    '- `data/`、`rd-pack-check.json`、`inputs.json`、`source-main340/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'redepart-fields.md': os.path.join(W, 'redepart-fields.md'), 'redepart-sample.html': os.path.join(W, 'redepart-sample.html'),
         'rd-01-带伤再出航.png': os.path.join(W, 'rd-01-带伤再出航.png'), 'rd-pack-check.json': os.path.join(W, 'rd-pack-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/redepart.json': os.path.join(W, 'data', 'redepart.json'), 'data/sample-states.json': os.path.join(W, 'data', 'sample-states.json'),
         'data/rd-check.json': os.path.join(W, 'rd-check.json'), 'data/rd-shots.json': os.path.join(W, 'shots', 'rd-shots.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main340/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main340 exists'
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
