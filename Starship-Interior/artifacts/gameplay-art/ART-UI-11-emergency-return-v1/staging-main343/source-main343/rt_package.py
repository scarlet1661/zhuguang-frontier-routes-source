# ART-UI-11 MAIN343 (Claude, 2026-11-04): freezes staging-main343 - 缺件返港 → 港口补给 → 再出航 on the same Ⅲ voyage: four decision frames
# x 720p / 1080p on the installed DriveWork342 captures, the rest of the chain by path, one clickable entry, the field map and gaps.
# Refuses if a check fails or the package exists. Usage: python rt_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main343'); SRC = os.path.join(K, 'source-main343'); PKG = os.path.join(K, 'staging-main343')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; SA = EV + 'ShippingAcceptance/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
VER = 'Starship-Unreal-Lab/Builds/Wayfarer-Playable-342/Windows/WayfarerCandidate/Automation/Verification/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
RC, SH, T, DS = J('rt-check.json'), J('shots-rt', 'rt-shots.json'), J('data', 'return-supply.json'), J('data', 'return-supply-states.json')
run = {'frames (%d) passed' % RC['checks']: RC['passed'], 'browser (%d) passed' % SH['checks']: SH['passed']}
_ar = open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read(); _top = _ar.split('## MAIN342')[0]
_top = _ar.split('## MAIN343')[0]
run['ArtRequests top is MAIN344 and asks for 缺件返港 → 补给一件 → 再出航 (read before freezing)'] = 'MAIN344' in [l for l in _ar.splitlines() if l.startswith('## MAIN')][0] and '缺件返港 → 补给一件 → 再出航' in _top
eq = {}
for key, v in SH['shots'].items():
    if v['img'] is None: continue
    shot = np.asarray(Image.open(os.path.join(W, 'shots-rt', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame or capture pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
NEW = ['rt-choice', 'rt-choice-haven', 'rt-f3-nokit', 'rt-supply', 'rt-supply-fail']; PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = 5 decision frames x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in NEW for r_ in ('720', '1080'))
PKGS = {U11 + 'staging-main342': '99bbabae', U11 + 'staging-main341': 'ba8eb4a9', U11 + 'staging-main340': '3cd76311', U11 + 'staging-main339r1': '87af707a'}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
SE, WB, EC = RT + 'WayfarerSession.cpp', RT + 'WayfarerWorkbench298.inl', RT + 'WayfarerEconomy.cpp'
CITES = [(EC, 'if(Port==TEXT("mine_surface"))return Buying&&Good==TEXT("ore")&&I(M(E,"mining"),"rules")==1;', '石脊矿港只卖矿石'),
         (SE, 'if(!WFEconomy::CanTrade(E,PortId,TEXT("parts"),true))return Reject("本站不供应抢修包");', '不卖工程配件的港口拒绝报价'),
         (SE, 'const int Price=WFEconomy::TradeTotal(E,PortId,TEXT("parts"),1,true);', '单价 = 本港一件工程配件买价'),
         (SE, 'return Commit(D,FString::Printf(TEXT("抢修包入柜 · −%d CR"),Price),TEXT("player"),TEXT("kit_supply"));', '买包提示'),
         (WB, 'Row298(Mid,TEXT("备件柜"),FString::Printf(TEXT("%d / %d"),I(E,"repair_kits"),WFEconomy::KitCapacity));', '补给页备件柜'),
         (WB, 'if(Has(Offer,"price"))Row298(Detail,TEXT("单价"),CR298(I(Offer,"price")),WFBenchColor::Text,true);', '补给页单价'),
         (WB, 'BenchAction(TEXT("supply:buy-kit"),TEXT("购买 1 件")', '补给页购买'),
         (WB, 'if(Port==G.Session.DeliveryPort())Tags.Add(TEXT("交付地"));', '去向框交付地标签'),
         (WB, 'if(WFCatalog::FindPlace(Port)->HasRepairYard)Tags.Add(TEXT("船坞"));', '去向框船坞标签'),
         (WB, 'auto Confirm=Button(TEXT("确认航向   C"),[this](){Command(TEXT("travel"));},true,FString(),false,true);', '去向框确认'),
         (RT + 'WayfarerSessionStellar.cpp', 'if(WFCatalog::FindPlace(L.Id)->HasRepairYard)Choices.AddUnique(L.Id);', '可选港：交付地、最近、有船坞'),
         (WB, 'else if(Pending)Row298(Right,TEXT("临修缺件"),TEXT("需 1 件抢修包"));', 'F3 缺件行'),
         (WB, 'BenchAction(TEXT("drive:supply"),TEXT("查看港口补给")', 'F3 靠港缺件「查看港口补给」'),
         (WB, 'BenchAction(TEXT("drive:helm"),TEXT("返回航行台")', 'F3 航行中「返回航行台」'),
         (WB, 'BenchActions->AddSlot().AutoHeight().Padding(0,4)[BenchButton(TEXT("yard:confirm"),TEXT("确认彻修"),[](){},false)];', '彻修价格待定时确认不可用'),
         (RT + 'WayfarerYard341Audit.inl', 'return Fail(TEXT("cockpit shows actual return and contract destinations"));', '主仪表同时给去向与交付地'),
         (RT + 'WayfarerYard341Audit.inl', 'return Fail(TEXT("buy one real kit at the intermediate port"));', '审计：中途港实买一件'),
         (RT + 'WayfarerYard341Audit.inl', 'return Fail(TEXT("F2 resumes the signed freight via normal departure"));', '审计：F2 续运走正常离港'),
         (SE, 'Make({{"kind","kit_install"},{"delta",0},', '旁路完成时扣件'),
         (WB, 'if(!SupplyError.IsEmpty())Line(Detail,SupplyError);', '买包失败原因写在单价下'),
         (WB, 'SupplyError=Result.Ok?FString():Result.Message;', '失败后按钮不变可重试'),
         (SE, 'return Failure(TEXT("保存失败，本次操作未生效。"));', '存档失败原文'),
         (RT + 'WayfarerClientHUD.cpp', 'void Line(TSharedRef<SVerticalBox> Box,const FString& Text,int Size=17)', 'Line 默认 17 号字'),
         (WB, 'Line(Detail,TEXT("货物仍在船上，未交付"),22);', 'F2 在途委托：货物未交付')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqual': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'm343-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
D1080, D720 = SA + '20261104-105254-playable273-drivework1080-3f69e4e2/', SA + '20261104-104804-playable273-drivework720-547a7d2b/'
CHAIN = ['return-drive-damaged', 'return-choice', 'return-haven', 'return-resumed', 'return-yard-inspect', 'return-yard-quote', 'return-yard-own', 'return-drive-equipped', 'return-drive-patched', 'return-stopover-order']
EQUIV = [('同一航次的现装链路实拍（1080p）', [D1080 + n + '.png' for n in CHAIN], 'DriveWork342 drivework1080 3f69e4e2'),
         ('同一航次的现装链路实拍（720p）', [D720 + n + '.png' for n in CHAIN], 'DriveWork342 drivework720 547a7d2b'),
         ('同一航次存档（价格与流水）', [VER + 'save_package_3f69e4e26c37450d8b971e29b09c8f75/campaign-unreal.json', VER + 'save_package_547a7d2b901c455fa17d59aee4f52e6d/campaign-unreal.json'], '自动化验收档，kit_buy −91 / kit_install cabinet'),
         ('补给页版式（另一存档）', [SA + '20261103-160117-playable273-supply1080-bb6ec164/supply-counter.png', SA + '20261103-160753-playable273-supply720-e98f4cce/supply-counter.png'], '只取字形与位置，读数不用'),
         ('诊断台临修与存档失败重进', [U11 + 'staging-main342/SHA256SUMS.txt'], 'staging-main342'),
         ('不返港：石脊落坪、交付、结算', [U11 + 'staging-main339r1/SHA256SUMS.txt'], 'staging-main339r1（同一份委托 BR-001）')]
for _, fl, _ in EQUIV:
    for f_ in fl: assert os.path.exists(rp(f_)), f_
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-redepart-main343-review.json', EV + 'DriveWork342/normal/visual-review.json'}
                | {p + '/SHA256SUMS.txt' for p in PKGS} | {f_ for _, fl, _ in EQUIV for f_ in fl}
                | {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')}
                | {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'rt_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
v0 = T['voyage']['1080']; P = -v0['kitBuy'][0]['delta']
md = ['# 缺件返港 → 港口补给 → 再出航 · 字段与缺口（ART-UI-11 · staging-main343）', '',
      '依据：ArtRequests MAIN343「随后用同一趟Ⅲ级货运做「缺件返港 → 补给 → 再出航」完整可点链路」与 MAIN344「优先完成同一趟Ⅲ级货运「缺件返港 → 补给一件 → 再出航」：同屏区分合同交付地和临时停靠港，抢修包使用当地一件工程配件的实时报价……补失败重试」，回执 `ART-UI-11-redepart-main343-review.json`、`ART-UI-11-takeover-main344-review.json`。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。MAIN344 的「修好一侧后继续交付」未在本包。', '',
      '**MAIN343 前半已冻结**：「派轮机员抢修 → 玩家中途接管」= `ART-UI-11-emergency-return-v1/staging-main342/`，SHA256SUMS `99bbabaed3f94c5228f665e8caa769987a6fad8b8e8d02bbb830acf5dd0b940f`（提交 d9271a64）；隔离前、隔离后、安装写盘成功时的负责人、件源、消耗点与存档失败重进见其 `takeover-fields.md` §0a、§2。', '',
      '## 0 同一航次', '',
      '- 委托 BR-001「%s」，交付地石脊矿港（签约，全程不变）；右推进 0.6666（67%%），上限 170 m/s；柜内 0 件；余额 %d CR。' % (v0['contract'], v0['opening']),
      '- 当地抢修包价：本航次在启明港实买一件，流水 `kit_buy` −%d CR，日志「抢修包入柜 · −%d CR」，余额 %d → %d CR；旁路完成时 `kit_install`（柜内件）一笔。两档运行的存档相同（§5）。' % (P, P, v0['opening'], v0['creditsEnd']),
      '- 石脊矿港不卖工程配件（%s），报价会拒为「本站不供应抢修包」（%s）；启明港有，单价 = 本港一件工程配件买价（%s）。' % (c['石脊矿港只卖矿石'], c['不卖工程配件的港口拒绝报价'], c['单价 = 本港一件工程配件买价']), '',
      '## 1 链路（入口 `return-supply-sample.html`）', '',
      '| 步 | 画面 | 玩家看到 / 决定 | 主动作 | 导航去向 | 余额 / 柜内 |', '|---|---|---|---|---|---|',
      '| 1 | 现装 return-drive-damaged | 右推进 67%%，柜内 0 件，临修缺件 需 1 件抢修包 | 返回航行台（%s） | 石脊矿港 | 1010 / 0 |' % c['F3 航行中「返回航行台」'],
      '| 2 | **`player/rt-choice`** | 去向框默认停在交付地；启明港一行「船坞 · 有抢修包」 | C 确认（%s） | 石脊矿港 | 1010 / 0 |' % c['去向框确认'],
      '| 3 | **`player/rt-choice-haven`** | 选启明港 | C 确认 | → 启明港 | 1010 / 0 |',
      '| 4 | 现装 return-resumed | 主仪表：去向 启明港，旁写交付地 石脊矿港（%s） | — | 启明港 | 1010 / 0 |' % c['主仪表同时给去向与交付地'],
      '| 5 | 现装 return-yard-inspect / -quote / -own | 船坞检测与报价预览：港供件与工时待定，「确认彻修」不可用（%s），可改件源、取消 | 查看报价 | 启明港 | 1010 / 0 |' % c['彻修价格待定时确认不可用'],
      '| 6 | **`player/rt-f3-nokit`** | 靠港缺件：柜内 0 件，临修缺件 需 1 件抢修包（%s） | 查看港口补给（%s） | 启明港 | 1010 / 0 |' % (c['F3 缺件行'], c['F3 靠港缺件「查看港口补给」']),
      '| 7 | **`player/rt-supply`** | 备件柜 0 / 2（%s），抢修包 单价 %d CR（%s） | 购买 1 件（%s） | 启明港 | 1010 → %d / 0 → 1 |' % (c['补给页备件柜'], P, c['补给页单价'], c['补给页购买'], v0['creditsEnd']),
      '| 7a | **`player/rt-supply-fail`** | 买包没存上：单价下一行「保存失败，本次操作未生效。」（%s、%s），余额与柜内不变 | 购买 1 件（原位重试，%s） | 启明港 | 1010 / 0 |' % (c['买包失败原因写在单价下'], c['存档失败原文'], c['失败后按钮不变可重试']),
      '| 8 | 现装 return-drive-equipped | 柜内 1 件，工位 维修区 · 系统诊断台 | 离座检修 | 启明港 | %d / 1 |' % v0['creditsEnd'],
      '| 9 | 文字卡（诊断台屏见 staging-main342） | 抢修右推进 → 接通应急旁路，完成写盘时扣件（%s） | 台前 2 次 | 启明港 | %d / 1 → 0 |' % (c['旁路完成时扣件'], v0['creditsEnd']),
      '| 10 | 现装 return-drive-patched | 83%% · 临修，上限 175 m/s；临修后彻修 启明港船坞 | — | 启明港 | %d / 0 |' % v0['creditsEnd'],
      '| 11 | 现装 return-stopover-order | 在途委托，去向石脊矿港，货物仍在船上 | 续运至石脊矿港（%s） | → 石脊矿港 | %d / 0 |' % (c['审计：F2 续运走正常离港'], v0['creditsEnd']), '',
      '- 操作数：返港补给全程 13（含船坞看价 2 次）；直接按签约交付 2（返回航行台、C）。点不可用的「确认彻修」只在旁边给原因，不计数、不扣款。',
      '- 不返港：2 上直接 C → 带伤去石脊矿港交付；石脊不供应抢修包。石脊落坪、交付、结算照 staging-main339r1。', '',
      '## 1a 合同交付地与临时停靠港在同一屏', '',
      '| 屏 | 交付地 | 临时停靠港 / 当前去向 | 画面 |', '|---|---|---|---|',
      '| 去向框 | 「石脊矿港　最近 · 交付地」 | 「启明港　船坞 · 有抢修包」 | `rt-choice`、`rt-choice-haven` |',
      '| 主仪表（续航） | 「交付地 石脊矿港」 | 去向「启明港」 | 现装 return-resumed |',
      '| F2 委托（在启明港） | 详情「去向 石脊矿港」+「货物仍在船上，未交付」（%s） | 左栏标题「启明港」 | 现装 return-stopover-order |' % c['F2 在途委托：货物未交付'],
      '| F2 补给 / F3 维修（在启明港） | 不重复 | 左栏标题「启明港」，提示条「已停靠 · 委托未交付」 | `rt-supply`、`rt-f3-nokit` |', '',
      '补给和维修页只回答「这里能不能补件、多少钱」，交付地留在玩家决定去向的屏（去向框、F2 委托），不在每页重复。', '',
      '## 2 新画面的字段映射', '',
      '| 画面 | 字串 | 出处 |', '|---|---|---|',
      '| rt-choice / -haven | 石脊矿港　最近 · 交付地 | 现装（%s、%s） |' % (c['去向框交付地标签'], c['可选港：交付地、最近、有船坞']),
      '| rt-choice / -haven | 启明港　船坞 · **有抢修包** | 「船坞」现装（%s）；**「有抢修包」为提案**：缺件时，对本港能报出抢修包价的港口加此标签 |' % c['去向框船坞标签'],
      '| rt-f3-nokit | 柜内 0 件；临修缺件　需 1 件抢修包；查看港口补给 | 现装（%s、%s）；与现装缺件实拍同字同位（逐像素同框，见 `data/return-supply.json` verify） |' % (c['F3 缺件行'], c['F3 靠港缺件「查看港口补给」']),
      '| rt-supply | 启明港 / 补给 6 选中；随船备件　备件柜 0 / 2；抢修包　单价 %d CR；购买 1 件 | 现装补给页（%s、%s、%s）；价格为本航次实录 |' % (P, c['补给页备件柜'], c['补给页单价'], c['补给页购买']),
      '| rt-supply-fail | 同上 +「保存失败，本次操作未生效。」 | 现装（%s、%s）；字号同 Line 默认 17（%s），位置按同航次 F2 实拍里文字行、数字行与其后 Line 的实测间距推算 |' % (c['买包失败原因写在单价下'], c['存档失败原文'], c['Line 默认 17 号字']), '',
      '## 3 字段缺口（另列）', '',
      '1. **去向框「有抢修包」**：需要按港口判断能否补件（不靠港时的 `RepairKitQuote(Port)`：卖工程配件且有货），只在柜内和手中都没有件时加。只写有无，不写价格：港口价格在靠港时结算（本航次进港先有 `market_tick`，再有 `kit_buy`），去向框里给价会与到港价不符。',
      '2. **买包后的补给页**：现装应显示「备件柜 1 / 2」和提示「抢修包入柜 · −%d CR」（%s），本包没有另画，入口直接转到 F3（现装实拍 return-drive-equipped）。' % (P, c['买包提示']),
      '3. **续运离港后的主仪表**：去向回到石脊矿港的离港画面没有同航次实拍；现装审计已验「F2 续运走正常离港」（%s）。' % c['审计：F2 续运走正常离港'],
      '4. **诊断台台前取景**：沿用 staging-main342 的缺口（台前 720p / 1080p 实拍、状态符号字形）。', '',
      '## 4 核对（720p 与 1080p，含按键）', '', '`m343-check.json` %d 项全过：' % len(run),
      '- 出帧 %d 项：底图都是同一航次的现装实拍；每个原字串在自己的像素上重建（字重、字号、笔位按残差）；「柜内 0 件」「临修缺件」「需 1 件抢修包」与现装缺件实拍逐像素同框，按钮字与「返回航行台」同字同线；补给页字形与位置取自现装补给页，两页标题与按钮框一致；只改编辑过的字串、选中行与按钮；两档字串一致；存档流水 −91 CR、1010 → 919 两档都核过。' % RC['checks'],
      '- 浏览器 %d 项：每张卡与画面或实拍逐像素相同，热区在卡内且互不重叠；返港补给全程 13 次操作、只扣 91 CR 一次、交付地不变、续运后去向回到石脊矿港；直接交付 2 次操作、无扣款；买包存档失败时不扣款不入柜，原位重试只扣一次；按住 C 只确认一次；按住 Enter 只买一件；「确认彻修」点了只给原因。' % SH['checks'],
      '- %d 个冻结包逐字节完好；%d 处现装事实仍在源码中；ArtRequests 顶部为 MAIN343。' % (len(PKGS), len(CITES)), '',
      '## 5 引用的实拍与存档（路径与 SHA256）', '', '| 内容 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl]
open(os.path.join(W, 'return-supply-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN343 缺件返港 → 港口补给 → 再出航（staging-main343）', '',
    '- MAIN343 前半「派轮机员抢修 → 玩家中途接管」已冻结：`../staging-main342/`，SHA256SUMS `99bbabae…`。',
    '- `return-supply-sample.html`：同一趟Ⅲ级货运的可点链路（现装实拍按路径引用，新画面插在决定处）。',
    '- `player/`：无标注新画面 × 720p / 1080p：`rt-choice`、`rt-choice-haven`（去向框「有抢修包」）、`rt-f3-nokit`（靠港缺件）、`rt-supply`（启明港补给 91 CR）、`rt-supply-fail`（买包存档失败、原位重试）。',
    '- `m343-01-缺件返港补给.png`：审阅板。`return-supply-fields.md`：同航次读数、链路、字段映射、字段缺口、核对、实拍与存档哈希。',
    '- `data/`、`m343-check.json`、`inputs.json`、`source-main343/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'return-supply-fields.md': os.path.join(W, 'return-supply-fields.md'), 'return-supply-sample.html': os.path.join(W, 'return-supply-sample.html'),
         'm343-01-缺件返港补给.png': os.path.join(W, 'm343-01-缺件返港补给.png'), 'm343-check.json': os.path.join(W, 'm343-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/return-supply.json': os.path.join(W, 'data', 'return-supply.json'), 'data/return-supply-states.json': os.path.join(W, 'data', 'return-supply-states.json'),
         'data/rt-check.json': os.path.join(W, 'rt-check.json'), 'data/rt-shots.json': os.path.join(W, 'shots-rt', 'rt-shots.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main343/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main343 exists'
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
