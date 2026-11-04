# ART-UI-11 MAIN344 (Claude, 2026-11-04): freezes staging-main344 - 石脊交付收尾 for BR-001 by two routes (带伤直接交付 / 经启明临修后交付),
# each reconciled on its own measured record; four new frames x 720p / 1080p, the rest by path; one clickable entry; field map and gaps.
# Refuses if a check fails or the package exists. Usage: python dl_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main344'); SRC = os.path.join(K, 'source-main344'); PKG = os.path.join(K, 'staging-main344')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
VER = 'Starship-Unreal-Lab/Builds/Wayfarer-Playable-342/Windows/WayfarerCandidate/Automation/Verification/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
DC, SH, T, DS = J('dl-check.json'), J('shots-dl', 'dl-shots.json'), J('data', 'delivery.json'), J('data', 'delivery-states.json')
run = {'frames (%d) passed' % DC['checks']: DC['passed'], 'browser (%d) passed' % SH['checks']: SH['passed']}
_ar = open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read(); _top = _ar.split('## MAIN344')[0]
run['ArtRequests top is MAIN345 and asks for the 带伤直达 / 经启明补件后续运 unloading and settlement comparison (read before freezing)'] = (
    'MAIN345' in [l for l in _ar.splitlines() if l.startswith('## MAIN')][0] and '带伤直达' in _top and '经启明补件后续运' in _top and '安装不收费' in _top)
eq = {}
for key, v in SH['shots'].items():
    if v['img'] is None: continue
    shot = np.asarray(Image.open(os.path.join(W, 'shots-dl', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
NEW = ['dl-unload-start', 'dl-unload-done', 'dl-ledger', 'dl-ledger-history']; PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = 4 new frames x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in NEW for r_ in ('720', '1080'))
PKGS = {U11 + 'staging-main343': '52494315', U11 + 'staging-main342': '99bbabae', U11 + 'staging-main341': 'ba8eb4a9', U11 + 'staging-main340': '3cd76311', U11 + 'staging-main339r1': '87af707a'}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
EC, BU, WB, SE, HUD, UL = RT + 'Private/WayfarerEconomy.cpp', RT + 'Private/WayfarerBusiness.cpp', RT + 'Private/WayfarerWorkbench298.inl', RT + 'Private/WayfarerSession.cpp', RT + 'Private/WayfarerClientHUD.cpp', RT + 'Private/WayfarerUILayout.cpp'
CITES = [(EC, 'auto Bill=ContractInvoice(*C,Legacy||!C->Cold?100:FMath::FloorToInt(N(Voyage,"quality")),Legacy?120:I(Voyage,"parts"));', '回执只取条款、冷链品质与泵芯'),
         (EC, 'const int Bonus=WFSecurity::Premium(M(D,"contract_terms"));', '风险津贴并入报酬'),
         (EC, 'auto Bill=Invoice(D);Set(D,"credits",I(D,"credits")+I(Bill,"net"));', '结算只加回执净额'),
         (EC, 'else if(Source==TEXT("cabinet")&&Stored>0)--Stored;', '安装只减柜内件'),
         (SE, 'Make({{"kind","kit_install"},{"delta",0},', '安装流水 0 CR'),
         (SE, 'auto Entry=Make({{"kind","kit_buy"},{"port",Dock()},{"delta",-Price}});', '购包流水 −单价'),
         (BU, 'else if(In(Kind,{"maintenance","kit_buy"}))Maintenance-=Delta;', '购包计入维修支出'),
         (BU, '{"maintenance",Maintenance},{"investment",Investment},{"realized",Freight+Sales-Cost-Maintenance},{"trades",Trades}});', '已实现 = 委托净收 + 售货损益 − 维修支出'),
         (WB, 'Line(Mid,JustPaid?TEXT("最近结算"):Industrial?TEXT("首趟工业运输"):TEXT("本期账本"),30);', '账本标题「最近结算」'),
         (WB, 'Row298(Mid,TEXT("维修支出"),CR298(I(Window,"maintenance")),WFBenchColor::Text,true);', '账本「维修支出」'),
         (WB, 'Row298(Right,TEXT("当前余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);', '账本「当前余额」'),
         (UL, 'if(Kind==TEXT("kit_buy"))return WFEconomy::PortName(S(E,"port"))+TEXT(" · 抢修包 1 件");', '流水「<港> · 抢修包 1 件」'),
         (UL, 'if(Kind==TEXT("contract"))return S(E,"id")+TEXT(" · 运输");', '流水「BR-001 · 运输」'),
         (UL, 'if(Kind==TEXT("market_tick"))return TEXT("抵达 ")+WFEconomy::PortName(S(E,"port"));', '流水「抵达 <港>」'),
         (HUD, 'if(Entry.Caption.IsEmpty())continue;', '无文案的流水不列（安装、开市）'),
         (HUD, 'Row->AddSlot().AutoWidth().Padding(10,0)[Label(FString::Printf(TEXT("%+d CR"),Entry.CashDelta.GetValue()),15)];', '流水金额 %+d CR，15 号字'),
         (RT + 'Public/WayfarerUILayout.h', 'ReadLedgerRows(const FWayfarerGameplay& Game,int32 MaxEntries=20);', '流水取最近 20 条')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqual': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'm344-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
R = U11 + 'staging-main339r1/player/'
EQUIV = [('带伤直接交付：卸货中 / 卸完 / 退出重进后账本', [R + '%s-%s.png' % (n, r) for n in ('rs-unload-start', 'rs-unload-done', 'rs-reload-ledger') for r in ('1080', '720')], 'staging-main339r1（已验收），Emergency339 实测'),
         ('带伤直接交付的实测记录', [EV + 'Emergency339/20261103-213538-282721/journey.json'], 'finalState：余额 1617，回执 1687 / 70 / 1617'),
         ('经启明临修路径的实测记录', [VER + 'save_package_3f69e4e26c37450d8b971e29b09c8f75/campaign-unreal.json', VER + 'save_package_547a7d2b901c455fa17d59aee4f52e6d/campaign-unreal.json'], 'DriveWork342：kit_buy −91、kit_install 0、余额 919，止于续运'),
         ('落坪：F1「交付并卸货」', [GA + 'ART-UI-07-berth-handoff-v1/staging-p0/keyframes/%s/k04-berthed.png' % r for r in ('1080', '720')], '同一控件，另一航次，读数不是本航次的'),
         ('返港补给与临修（上一段）', [U11 + 'staging-main343/SHA256SUMS.txt', U11 + 'staging-main342/SHA256SUMS.txt'], 'staging-main343 / 342')]
for _, fl, _ in EQUIV:
    for f_ in fl: assert os.path.exists(rp(f_)), f_
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-return-supply-main344-review.json',
                DOC + 'ArtContracts/ART-UI-11-takeover-main344-review.json'} | {p + '/SHA256SUMS.txt' for p in PKGS} | {f_ for _, fl, _ in EQUIV for f_ in fl}
                | {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')}
                | {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'dl_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
d, p = T['records']['direct'], T['records']['patched-1080']
md = ['# 石脊交付收尾 · 两条路径对账与字段映射（ART-UI-11 · staging-main344）', '',
      '依据：ArtRequests MAIN344「把同一笔Ⅲ级食品委托串到石脊落坪、卸货和结算，对照直接带伤交付和经启明临修后交付。分别对账合同净收入、购包支出和零金额安装……没有实测的数字留空」与 MAIN345「交付「带伤直达」与「经启明补件后续运」两条线在石脊的卸货、结算对照……报价取对应存档，安装不收费」，补给验收回执「两种结局不合并记账」。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。', '',
      '说明：「带伤直达」的实测档 Emergency339 中途改航启明港、停靠后未花钱又回石脊交付（日志「改航至启明港」），钱款与直达相同：回执不含航线（§1 规则列），这一趟也没有任何支出流水。', '',
      '## 1 对账（每条路径用自己的实测档）', '',
      '| 项 | 带伤直接交付 | 经启明临修后交付 | 规则 |', '|---|---|---|---|',
      '| 实测档 | Emergency339 原生航次（`journey.json` finalState） | DriveWork342 验收档（`campaign-unreal.json`，止于续运） | 两档不合并记账 |',
      '| 起始余额 | %d CR | %d CR | 各自开局 |' % (d['opening'], p['opening']),
      '| 购包支出 | 无 | **−%d CR**（启明港，`kit_buy`） | %s；账本计入维修支出（%s） |' % (-p['kitBuy'][0]['delta'], c['购包流水 −单价'], c['购包计入维修支出']),
      '| 安装 | 无（右推进仍 67%%，未修） | **0 CR**（`kit_install`，柜内件 1 → 0，余额不变 %d） | %s；只减柜内件（%s） |' % (p['credits'], c['安装流水 0 CR'], c['安装只减柜内件']),
      '| 合同净收入 | **+%d CR**（回执 报酬 %d / 服务费 −%d） | 未实测，留空 | 回执只取合同条款、冷链品质、泵芯和风险津贴（%s、%s），不含抢修包与航线；按规则同为 1617，待实测 |' % (
          d['contract'][0], d['receipt']['gross'], d['receipt']['service'], c['回执只取条款、冷链品质与泵芯'], c['风险津贴并入报酬']),
      '| 最终余额 | **%d CR** | 未实测，留空 | 结算只加回执净额（%s）；按规则 919 + 1617 = 2536，待实测 |' % (d['credits'], c['结算只加回执净额']),
      '| 账本「最近结算」 | 委托净收 1617 · 维修支出 0 · 已实现 1617；期间净变动 1617 · 余额 1617 | 维修支出 91（实测）；委托净收、已实现、期间净变动、余额留空 | 已实现 = 委托净收 + 售货损益 − 维修支出（%s） |' % c['已实现 = 委托净收 + 售货损益 − 维修支出'], '',
      '玩家画面里只出现实测数；推算值只写在本表的「规则」列。', '',
      '## 2 流程（入口 `delivery-sample.html`，卡外切换路径）', '',
      '| 步 | 带伤直接交付 | 经启明临修后交付 | 是否新画 |', '|---|---|---|---|',
      '| 落坪 | 文字卡：F1「交付并卸货」，右推进 67%，上限 170 m/s | 文字卡：同一控件，右推进 83% · 临修，上限 175 m/s | 否：同一控件见 ART-UI-07 k04-berthed（另一航次）；读数差别不改变选择 |',
      '| 卸货中 | staging-main339r1 `rs-unload-start`（结算 +1617 CR · 卸货中） | **`player/dl-unload-start`**（结算 +____ CR · 卸货中） | 新：金额未实测 |',
      '| 卸完 | `rs-unload-done`（交付完成 · +1617 CR） | **`player/dl-unload-done`**（交付完成 · +____ CR） | 新：金额未实测 |',
      '| 账本 | `rs-reload-ledger` | **`player/dl-ledger`** | 新：维修支出 91，其余留空 |',
      '| 历史流水 | 文字卡（Emergency339 实录 6 行） | **`player/dl-ledger-history`** | 新：购包一行、安装 0 CR 一行 |', '',
      '## 3 新画面的字段映射', '',
      '| 画面 | 字串 | 出处 |', '|---|---|---|',
      '| dl-unload-start / -done | 「结算 +____ CR · 卸货中」「交付完成 · +____ CR」 | staging-main339r1 原帧逐串重建，只把数字换成同宽空线；720p「交付完成」提示照原帧折成两行 |',
      '| dl-ledger | 最近结算（%s）；委托净收 ____ CR；售货损益 0 CR；维修支出 **91 CR**（%s）；已实现 ____ CR；现金：期间净变动 ____ CR；当前余额 ____ CR（%s）；当前在船成本 0 CR | 原帧逐串重建（Barlow，残差 ≤ 0.2）；91 CR 右缘对齐原值 |' % (c['账本标题「最近结算」'], c['账本「维修支出」'], c['账本「当前余额」']),
      '| dl-ledger-history | 收起历史流水；BR-001 · 运输 +____ CR（%s）；抵达 石脊矿港 +0 CR（%s）；**右推进临修 · 抢修包 1 件 +0 CR（提案）**；启明港 · 抢修包 1 件 -91 CR（%s）；抵达 启明港 +0 CR；BR-001 +0 CR ×2；抵达 青禾地表港 +0 CR | 现装流水（%s、%s、%s）；行距与字号按 Label 15 与 Padding(0,5) 推算，没有展开流水的实拍 |' % (
          c['流水「BR-001 · 运输」'], c['流水「抵达 <港>」'], c['流水「<港> · 抢修包 1 件」'], c['流水金额 %+d CR，15 号字'], c['流水取最近 20 条'], c['无文案的流水不列（安装、开市）']), '',
      '## 4 字段缺口（另列）', '',
      '1. **临修路径的石脊结算未实测**：DriveWork342 档止于续运。请在同一档续跑到石脊交付，记下回执、账本「最近结算」与余额，替换本包的空线。',
      '2. **零金额安装在流水里看不到**：`kit_install` 没有文案，被跳过（%s）。提案文案「右推进临修 · 抢修包 1 件」，金额 +0 CR，让玩家看到件已用掉、没有再扣钱。' % c['无文案的流水不列（安装、开市）'],
      '3. **接单两行只写「BR-001 +0 CR」**：`agriculture_accept` 与 `mining_accept` 都取 id 作文案，两行同名。建议合成一行「BR-001 · 接单」或不列。',
      '4. **展开后的历史流水没有实拍**：本包按 Slate 规则排版，请实拍对位。', '',
      '## 5 引用的实拍与记录（路径与 SHA256）', '', '| 内容 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl] + ['',
      '## 核对（720p 与 1080p）', '', '`m344-check.json` %d 项全过：' % len(run),
      '- 出帧 %d 项：两份实测档的数值（Emergency339 0 → 1617、回执 1687 / 70 / 1617；DriveWork342 1010 → 919、kit_buy −91、kit_install 0、未交付）由脚本读档核对；底图与冻结的 staging-main339r1 原帧逐字节相同；每个改动的字串先在原帧上重建（残差 ≤ 0.2）；只改动金额、按钮字与新增流水；两档字串一致；玩家图不出现说明用语。' % DC['checks'],
      '- 浏览器 %d 项：每张卡与画面逐像素相同；两条路径都能从落坪走到账本；临修路径展开 / 收起历史流水；侧栏对账：带伤 0 / +1617 / 1617，临修 1010 / −91 / 0 / 空 / 空。' % SH['checks'],
      '- %d 个冻结包逐字节完好；%d 处现装事实仍在源码中；ArtRequests 顶部为 MAIN345。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'delivery-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN344 / MAIN345 石脊交付收尾（staging-main344）', '',
    '- `delivery-sample.html`：同一笔 BR-001 的两条交付路径（卡外切换），侧栏分别对账。',
    '- `player/`：无标注新画面 × 720p / 1080p（经启明临修后交付）：`dl-unload-start`、`dl-unload-done`（结算金额留空）、`dl-ledger`（维修支出 91，其余留空）、`dl-ledger-history`（购包 -91 CR、安装 +0 CR）。',
    '- 带伤直接交付照用 staging-main339r1 的 `rs-unload-start`、`rs-unload-done`、`rs-reload-ledger`。',
    '- `m344-01-石脊交付收尾.png`：对照审阅板。`delivery-fields.md`：对账、流程、字段映射、字段缺口、引用哈希、核对。',
    '- `data/`、`m344-check.json`、`inputs.json`、`source-main344/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'delivery-fields.md': os.path.join(W, 'delivery-fields.md'), 'delivery-sample.html': os.path.join(W, 'delivery-sample.html'),
         'm344-01-石脊交付收尾.png': os.path.join(W, 'm344-01-石脊交付收尾.png'), 'm344-check.json': os.path.join(W, 'm344-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/delivery.json': os.path.join(W, 'data', 'delivery.json'), 'data/delivery-states.json': os.path.join(W, 'data', 'delivery-states.json'),
         'data/dl-check.json': os.path.join(W, 'dl-check.json'), 'data/dl-shots.json': os.path.join(W, 'shots-dl', 'dl-shots.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main344/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main344 exists'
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
