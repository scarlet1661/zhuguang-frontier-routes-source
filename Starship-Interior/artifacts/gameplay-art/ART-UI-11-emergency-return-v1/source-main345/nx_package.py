# ART-UI-11 MAIN345 (Claude, 2026-11-04): freezes staging-main345 - BR-001 卸货中退出 → 重进 → F2 账本 on both routes with the measured amounts,
# then 石脊 下一单 (compare income and route risk, accept, load) on the 补件 route. Seven new frames x 720p / 1080p, one clickable entry, field map.
# Refuses if a check fails or the package exists. Usage: python nx_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main345'); SRC = os.path.join(K, 'source-main345'); PKG = os.path.join(K, 'staging-main345')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; SA = EV + 'ShippingAcceptance/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
LC, NC, SH, LG, NX = J('lg-check.json'), J('nx-check.json'), J('shots-nx', 'nx-shots.json'), J('data', 'ledger.json'), J('data', 'next-order.json')
run = {'ledger frames (%d) passed' % LC['checks']: LC['passed'], 'next-order frames (%d) passed' % NC['checks']: NC['passed'], 'browser (%d) passed' % SH['checks']: SH['passed']}
_ar = open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read(); _top = _ar.split('## MAIN344')[0]
run['ArtRequests top is MAIN345 with the measured 石脊 settlement (read before freezing)'] = 'MAIN345' in [l for l in _ar.splitlines() if l.startswith('## MAIN')][0] and '石脊结算实测' in _top and '2536' in _top and '2627' in _top
eq = {}
for key, v in SH['shots'].items():
    if v['img'] is None: continue
    shot = np.asarray(Image.open(os.path.join(W, 'shots-nx', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
NEW = ['lg-direct', 'lg-patched', 'lg-patched-open', 'nx-relief', 'nx-ore', 'nx-medical', 'nx-accepted']; PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = 7 new frames x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in NEW for r_ in ('720', '1080'))
PKGS = {U11 + 'staging-main344': 'a215093f', U11 + 'staging-main343': '52494315', U11 + 'staging-main342': '99bbabae', U11 + 'staging-main341': 'ba8eb4a9',
        U11 + 'staging-main340': '3cd76311', U11 + 'staging-main339r1': '87af707a'}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
SE, WB, EC, BU, HUD, UL, VW = RT + 'WayfarerSession.cpp', RT + 'WayfarerWorkbench298.inl', RT + 'WayfarerEconomy.cpp', RT + 'WayfarerBusiness.cpp', RT + 'WayfarerClientHUD.cpp', RT + 'WayfarerUILayout.cpp', RT + 'WayfarerView.cpp'
CITES = [(SE, '{"order_key","relief"}', '新订单默认边境补给'),
         (SE, 'Set(D,"destination",WFEconomy::Other(Dock()));return D;', '新订单默认去向 = 另一港'),
         (EC, 'FString Other(const FString& Port){return Port==TEXT("haven")?TEXT("relay"):TEXT("haven");}', '石脊的另一港是启明港'),
         (SE, 'else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)Reason=TEXT("请到")+WFEconomy::PortName(C->FixedOrigin)+TEXT("接取这份委托。");', '固定始发不在本港：请到…接取'),
         (SE, 'Reason=WFEconomy::Remaining(E)==0?TEXT("地区补给需求已满足。"):TEXT("当前港没有可接取的温室补给。");', '温室补给只在启明 / 远望'),
         (SE, 'DriveDamageCandidate&&!B(M(State,"voyage"),"legacy")&&I(Risk,"tier")==3;', 'Ⅲ 单才有推进中弹风险'),
         (RT + 'WayfarerMining.cpp', 'if(Id==TEXT("mine_ore")&&I(N,"ore")<12)return', '矿料外运要 12 U 矿料'),
         (WB, 'if(B(Q,"driveAtRisk")&&B(Q,"selectable"))Line(Detail,TEXT("推进舱可能中弹，临修只能恢复部分推力。"),17);', '现装中弹提示'),
         (WB, 'Line(Detail,TEXT("已接单"),22);', '接单后「已接单」'),
         (WB, 'BenchAction(TEXT("act:load"),OrderStepLabel(TEXT("load")),[this](){LoadFromOrders();}', '接单后主动作装货'),
         (WB, 'BenchAction(TEXT("act:next"),OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();}', '已结算时「查看新订单」'),
         (VW, '{TEXT("load"),TEXT("一键装货")}', '动作名「一键装货」'),
         (VW, '{TEXT("next"),TEXT("查看新订单")}', '动作名「查看新订单」'),
         (WB, 'Row298(Mid,TEXT("已实现"),CR298(I(Window,"realized")),WFBenchColor::Text,true);', '账本「已实现」'),
         (WB, 'Row298(Mid,TEXT("维修支出"),CR298(I(Window,"maintenance")),WFBenchColor::Text,true);', '账本「维修支出」'),
         (WB, 'Row298(Right,TEXT("当前余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);', '账本「当前余额」'),
         (BU, '{"maintenance",Maintenance},{"investment",Investment},{"realized",Freight+Sales-Cost-Maintenance},{"trades",Trades}});', '已实现 = 委托净收 + 售货损益 − 维修支出'),
         (BU, 'else if(In(Kind,{"maintenance","kit_buy"}))Maintenance-=Delta;', '购包计入维修支出'),
         (HUD, 'const FString Key=TEXT("ledger"),Name=TEXT("历史流水");', '现装「历史流水」'),
         (HUD, 'if(Entry.Caption.IsEmpty())continue;', '安装流水无文案被跳过'),
         (UL, 'if(Kind==TEXT("kit_buy"))return WFEconomy::PortName(S(E,"port"))+TEXT(" · 抢修包 1 件");', '流水「启明港 · 抢修包 1 件」'),
         (UL, 'if(Kind==TEXT("contract"))return S(E,"id")+TEXT(" · 运输");', '流水「BR-001 · 运输」')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqual': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'm345-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
R = U11 + 'staging-main339r1/player/'
EQUIV = [('Supply345 石脊结算实测', [EV + 'Supply345/20261104-131439-039637/journey.json', EV + 'Supply345/20261104-131439-039637/reopen.json'], '两条路线的账本窗口（WFBusiness::Summary）与重进结果'),
         ('账本底图与卸货中', [R + 'rs-reload-ledger-1080.png', R + 'rs-reload-ledger-720.png', R + 'rs-unload-start-1080.png', R + 'rs-unload-start-720.png'], 'staging-main339r1（已验收，石脊）'),
         ('委托页底图', [SA + '20261103-160117-playable273-supply1080-bb6ec164/supply-counter.png', SA + '20261103-160753-playable273-supply720-e98f4cce/supply-counter.png'], '现装 F2 实拍，MAIN340 / 341 委托帧同一底图'),
         ('现装委托页列表对照（MAIN343，启明港）', [SA + '20261104-111428-playable273-risk1080-4a88e876/intercept-offer.png', SA + '20261104-111545-playable273-risk720-b88f0972/intercept-offer.png'], '固定航线各行净收与等级一致')]
for _, fl, _ in EQUIV:
    for f_ in fl: assert os.path.exists(rp(f_)), f_
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md'} | {p + '/SHA256SUMS.txt' for p in PKGS} | {f_ for _, fl, _ in EQUIV for f_ in fl}
                | {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')}
                | {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'nx_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
m = LG['measured']['journey']; d, p = m['direct'], m['afterRepair']
OF = {o['id']: o for o in NX['offers']}; G = {3: 'Ⅲ', 2: 'Ⅱ', 1: 'Ⅰ'}
md = ['# 石脊结清 BR-001 → 下一单 · 字段映射（ART-UI-11 · staging-main345）', '',
      '依据：ArtRequests MAIN345「石脊结算实测」与用户要求：先补「卸货中退出 → 重进 → F2 账本」并按回执填两条路线的实际金额，账本打开就看清本趟净赚，主动展开才列购件与安装；随后做「石脊结清上一单 → 比较下一单的收益与航线风险 → 接单 → 开始装货」。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。', '',
      '## 1 两条路线的实测金额（Supply345 `journey.json` / `reopen.json`，两次读档一致）', '',
      '| 项 | 带伤直达 | 经启明补件 | 账本字段 |', '|---|---|---|---|',
      '| 期初 | %d CR | %d CR | 结算窗口 opening |' % (d['opening'], p['opening']),
      '| 委托净收 | +%d CR | +%d CR | freightNet（回执 1687 / −70） |' % (d['freightNet'], p['freightNet']),
      '| 购包 | 无 | −%d CR | 计入维修支出（%s） |' % (p['maintenance'], c['购包计入维修支出']),
      '| 安装 | 无 | 0 CR | `kit_install` 不动钱 |',
      '| 本趟净赚 | **+%d CR** | **+%d CR** | 现装「已实现」（%s、%s） |' % (d['realized'], p['realized'], c['账本「已实现」'], c['已实现 = 委托净收 + 售货损益 − 维修支出']),
      '| 期末余额 | **%d CR** | **%d CR** | 当前余额（%s） |' % (d['credits'], p['credits'], c['账本「当前余额」']),
      '| 退出方式 | 确认交付后、卸货动画中退出 | 卸完再退出 | 重进时货舱已空、款已入账，第二进程不可再领 |', '',
      '## 2 重进后的账本（提案：先看净赚，展开才看流水）', '',
      '| 画面 | 中栏「最近结算」 | 右栏「现金」 | 展开 |', '|---|---|---|---|',
      '| `lg-direct` | 本趟净赚 1617 CR；展开BR-001 结算单 | 当前余额 2627 CR；展开本趟流水 | 本趟流水只有「BR-001 · 运输 +1617 CR」（入口里是文字卡） |',
      '| `lg-patched` | 本趟净赚 1526 CR；展开BR-001 结算单 | 当前余额 2536 CR；展开本趟流水 | — |',
      '| `lg-patched-open` | 同上 | 收起本趟流水；BR-001 · 运输 +1617 CR / 右推进临修 · 抢修包 1 件 +0 CR / 启明港 · 抢修包 1 件 -91 CR | 新顺序同现装流水（新在上） |', '',
      '- 「本趟净赚」= 现装「已实现」（结算窗口里委托净收 + 售货损益 − 维修支出），挪到第一行并改名；同屏重复的「委托净收」「售货损益 0」「维修支出」「期间净变动」「当前在船成本 0」默认不再列，购包与安装进「本趟流水」。',
      '- 「本趟流水」= 现装「历史流水」（%s）只取本趟有钱或有件进出的条目：运输、购包（%s）、安装。安装在现装流水里没有文案、被跳过（%s），这里补「右推进临修 · 抢修包 1 件 +0 CR」。' % (c['现装「历史流水」'], c['流水「启明港 · 抢修包 1 件」'], c['安装流水无文案被跳过']),
      '- 字形与位置：在已验收的 staging-main339r1 `rs-reload-ledger` 上逐串重建（残差 ≤ 0.35），两个展开按钮连框上移到第一行下方，间距同原帧。', '',
      '## 3 石脊下一单（补件路线：右推进 83% · 临修，上限 175 m/s，柜内 0 件）', '',
      '查看新订单（%s、%s）后：默认选中边境补给（%s），去向启明港（%s、%s）。报价照现装运价：等级 = 1 + min(2, 航段暴露 + 货值点)，津贴 0 / 15 / 35%%。' % (
          c['已结算时「查看新订单」'], c['动作名「查看新订单」'], c['新订单默认边境补给'], c['新订单默认去向 = 另一港'], c['石脊的另一港是启明港']), '',
      '| 委托 | 等级 | 货量 | 净收入上限 | 在石脊 |', '|---|---|---|---|---|'] + [
      '| %s | %s | %d U | %d CR | %s |' % (o['name'], G[o['tier']], o['units'], o['net'], o['reason'] or '可接（去%s）' % o['dest']) for o in NX['offers']] + ['',
      '- 固定航线各行与现装启明港委托页（MAIN343 实拍）一致：精密 Ⅲ 2090、矿场备件 Ⅱ 1540、矿料 Ⅱ 1827、食品 Ⅲ 1617 等。不可接的行照现装写原因（%s、%s），矿料外运要矿场有 12 U 矿料（实测 %d U，%s）。' % (
          c['固定始发不在本港：请到…接取'], c['温室补给只在启明 / 远望'], 12, c['矿料外运要 12 U 矿料']),
      '- 详情：现装 Orders299 各行；Ⅱ / Ⅲ 单加已验收的 MAIN341 规则行「右推进　限功 83%%　上限 175 m/s」；Ⅲ 单的现装中弹提示（%s）在柜内与手中都无件时改为一句「推进舱可能中弹，柜内无抢修包，中弹后无法临修。」，不再另加缺件句（石脊不卖抢修包）。' % c['现装中弹提示'],
      '- 接单后：详情加「已接单」（%s），主动作「一键装货」（%s、%s），其余行点了写「请先完成当前委托。」。装货动画照现装 F3，不另画。' % (c['接单后「已接单」'], c['接单后主动作装货'], c['动作名「一键装货」']), '',
      '| 画面 | 选中 | 决定点 |', '|---|---|---|',
      '| `nx-relief` | 边境补给 Ⅱ 12 U 1310 | 查看新订单后的默认 |',
      '| `nx-ore` | 石脊矿料外运 Ⅱ 12 U 1827 | 本港出货，Ⅱ，只写已有伤情 |',
      '| `nx-medical` | 医疗专送 Ⅲ 4 U 1145 | 可能再中弹，柜内无件 |',
      '| `nx-accepted` | 石脊矿料外运（已接单） | 一键装货 |', '',
      '## 4 字段缺口（另列）', '',
      '1. **账本改版**：Ledger298 默认只列「本趟净赚」（= 已实现）与「当前余额」；「历史流水」改为「本趟流水」，只列本趟有钱或有件进出的条目。',
      '2. **安装流水文案**：`kit_install` 加文案「右推进临修 · 抢修包 1 件」（或左推进），金额 +0 CR。',
      '3. **委托详情的伤情行与无件中弹句**：MAIN341 规则行尚未接入；无件时的中弹句是提案。',
      '4. **直达路线的下一单**：画面同补件路线，只是右推进写「受损 67%　上限 170 m/s」，未另画。',
      '5. **底图**：委托页用 MAIN340 / 341 同一张 F2 实拍（启明港机库背景），账本用 staging-main339r1 已验收帧；石脊停机坪实拍待补。', '',
      '## 5 引用（路径与 SHA256）', '', '| 内容 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (mm, f_, sha(rp(f_)), note) for mm, fl, note in EQUIV for f_ in fl] + ['',
      '## 核对（720p 与 1080p）', '', '`m345-check.json` %d 项全过：' % len(run),
      '- 账本出帧 %d 项：两次读档金额一致；本趟流水三条与存档流水一致；底图与冻结原帧逐字节相同；改动只在账本两栏；两档字串一致。' % LC['checks'],
      '- 下一单出帧 %d 项：固定航线各行与现装 MAIN343 实拍相符；石脊可接五单；伤情行与中弹句出现条件；只改编辑过的控件；两档字串一致。' % NC['checks'],
      '- 浏览器 %d 项：每张卡与画面逐像素相同，热区在卡内且互不重叠；直达：卸货中 → 退出重进 → 账本（1617 / 2627）；补件：账本（1526 / 2536）→ 展开 / 收起本趟流水 → 委托 → 查看新订单 → 比较 → 不可接的行给原因 → 按住 Enter 只接一次 → 一键装货。' % SH['checks'],
      '- %d 个冻结包逐字节完好；%d 处现装事实仍在源码中；ArtRequests 顶部为 MAIN345。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'settle-next-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN345 石脊结清与下一单（staging-main345）', '',
    '- `settle-next-sample.html`：BR-001 卸货中退出 → 重进 → F2 账本（两条路线，卡外切换），补件路线接着查看新订单 → 比较 → 接单 → 一键装货。',
    '- `player/`：无标注新画面 × 720p / 1080p：`lg-direct`、`lg-patched`、`lg-patched-open`（账本）；`nx-relief`、`nx-ore`、`nx-medical`、`nx-accepted`（石脊下一单）。',
    '- `m345-01-石脊结清与下一单.png`：审阅板。`settle-next-fields.md`：实测金额、账本改法、下一单报价与条件、字段缺口、引用哈希、核对。',
    '- `data/`、`m345-check.json`、`inputs.json`、`source-main345/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'settle-next-fields.md': os.path.join(W, 'settle-next-fields.md'), 'settle-next-sample.html': os.path.join(W, 'settle-next-sample.html'),
         'm345-01-石脊结清与下一单.png': os.path.join(W, 'm345-01-石脊结清与下一单.png'), 'm345-check.json': os.path.join(W, 'm345-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/ledger.json': os.path.join(W, 'data', 'ledger.json'), 'data/next-order.json': os.path.join(W, 'data', 'next-order.json'),
         'data/settle-next-states.json': os.path.join(W, 'data', 'settle-next-states.json'), 'data/lg-check.json': os.path.join(W, 'lg-check.json'),
         'data/nx-check.json': os.path.join(W, 'nx-check.json'), 'data/nx-shots.json': os.path.join(W, 'shots-nx', 'nx-shots.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main345/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main345 exists'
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
