# ART-UI-11 MAIN341 (Claude, 2026-11-04): freezes staging-main341 - (1) the E341-01/02 corrections of 带伤再出航 (three new cases; the six
# MAIN340 frames are unchanged under the narrowed rule and loaded by path), (2) the F3 推进舱抢修 decision flow (six new frames, the drill captures
# after a choice by path), two clickable entries, the field map with drill / formal conditions, keys and 720p / 1080p evidence.
# Refuses if a check fails or the package exists. Usage: python m341_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main341'); SRC = os.path.join(K, 'source-main341'); PKG = os.path.join(K, 'staging-main341')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
RD, F3, SR, SF = J('rd-check.json'), J('f3-check.json'), J('shots-rd', 'rd-shots.json'), J('shots-f3', 'f3-shots.json')
R, F = J('data', 'redepart.json'), J('data', 'f3repair.json')
run = {'再出航 frames (%d) passed' % RD['checks']: RD['passed'], 'F3 frames (%d) passed' % F3['checks']: F3['passed'],
       '再出航 browser (%d) passed' % SR['checks']: SR['passed'], 'F3 browser (%d) passed' % SF['checks']: SF['passed']}
_ar = open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read()
run['ArtRequests top is MAIN342 and asks to freeze the work-main341 samples (read before freezing)'] = 'MAIN342' in [l for l in _ar.splitlines() if l.startswith('## MAIN')][0] and '沿用 work-main341' in _ar.split('## MAIN341')[0]
# 核准 (MAIN342): the installed rules replayed on the states the samples show
allowed = lambda kits, issued, job=False: (not job) and (issued or kits > 0)                      # Session::Allowed(drive_*), NeedsPatch true
stock = lambda kits, issued: '柜内 %d 件' % kits + (' · 已领 1 件' if issued else '')                # Work298 Stock
station = lambda kits, issued, job=False: issued or kits > 0 or job                                # Work298 NeedsStation (Pending true)
source = lambda issued: 'issued' if issued else 'cabinet'                                          # Session::Act field_job.source
def install(kits, issued, src):                                                                    # Economy::ApplyKitEntry kit_install
    if src == 'issued' and issued: return kits, False
    if src == 'cabinet' and kits > 0: return kits - 1, issued
    return None
armed = lambda candidate, tier: candidate and tier == 3                                            # Session::Act accept ArmedDrive
RSF = J('data', 'redepart-states.json')['frames']
run['核准 柜 0 手 1：抢修右推进可用，F3 写「柜内 0 件 · 已领 1 件」并指向系统诊断台，工单用手中件，装上后柜内 0 件、手中 0 件'] = (
    allowed(0, True) and stock(0, True) == '柜内 0 件 · 已领 1 件' and station(0, True) and source(True) == 'issued' and install(0, True, 'issued') == (0, False))
run['核准 柜 0 手 0：不能临修，F3 写临修缺件'] = not allowed(0, False) and not station(0, False) and install(0, False, 'cabinet') is None
run['核准 柜 1 手 0：工单用柜内件，装上后柜内 0 件'] = allowed(1, False) and source(False) == 'cabinet' and install(1, False, 'cabinet') == (0, False)
run['核准 Ⅱ级或候选关闭不生成推进命中，只有候选开的Ⅲ级会'] = not armed(True, 2) and not armed(False, 3) and not armed(True, 1) and armed(True, 3)
run['再出航画面与核准一致：rd-hand 列备件且不出缺件句，rd-tier2 / rd-candidate-off 只列伤情'] = (RSF['rd-hand']['hitLines'] and RSF['rd-hand']['hand'] and not RSF['rd-hand']['hint']
    and RSF['rd-tier2']['extraLines'] and not RSF['rd-tier2']['hitLines'] and RSF['rd-candidate-off']['extraLines'] and not RSF['rd-candidate-off']['hitLines'])
eq = {}
for tag, SH, sub in (('rd', SR, 'shots-rd'), ('f3', SF, 'shots-f3')):
    for key, v in SH['shots'].items():
        if v['img'] is None: continue
        shot = np.asarray(Image.open(os.path.join(W, sub, v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
        eq['%s/%s' % (tag, key)] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame or reference pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
NEWF = ['rd-hand', 'rd-tier2', 'rd-candidate-off'] + list(F['states'])
PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = 3 再出航 cases + 6 F3 frames, x 2'] = PLAYER == sorted('%s-%s.png' % (f_, r_) for f_ in NEWF for r_ in ('720', '1080'))
PKGS = {U11 + 'staging-main340': '3cd76311', U11 + 'staging-main339r1': '87af707a', GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0': ''}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
SE = RT + 'Private/WayfarerSession.cpp'; HUD = RT + 'Private/WayfarerClientHUD.cpp'; WB = RT + 'Private/WayfarerWorkbench298.inl'
CITES = [(SE, 'const bool ArmedDrive=DriveDamageCandidate && I(Risk,"tier")==3;', '推进命中只在候选开且Ⅲ级'),
         (SE, '(B(E,"kit_issued")||I(E,"repair_kits")>0);', '手中件或柜内件都能抢修'),
         (SE, 'const int Price=WFEconomy::TradeTotal(E,PortId,TEXT("parts"),1,true);', '抢修包单价 = 当港一件工程配件买价'),
         (SE, 'if(I(E,"repair_kits")+int(B(E,"kit_issued"))>=WFEconomy::KitCapacity)return Reject("随船抢修包已备齐");', '柜容量按柜内 + 已领用'),
         (SE, '{"source",B(M(D,"economy"),"kit_issued")?"issued":"cabinet"}', '正式抢修先用手中件'),
         (RT + 'Private/WayfarerInterface226.cpp', 'A.Reason=TEXT("缺抢修包");R.Actions.Add(A);', '正式检修工位缺件时「缺抢修包」'),
         (RT + 'Private/WayfarerView.cpp', 'if(Id==TEXT("drive_starboard"))return TEXT("抢修右推进");', '正式动作「抢修右推进」'),
         (HUD, 'Cmd(Body,Trim?TEXT("恢复双机全推"):TEXT("配平推力"),Trim?TEXT("practice:fullthrust"):TEXT("practice:balance"),!P.Paused);', '演练：配平推力 / 恢复双机全推'),
         (HUD, 'if(J.Stage==EPatchStage::Standby)Cmd(Body,TEXT("派轮机员抢修"),TEXT("patch:dispatch"),!P.Paused);', '演练：派轮机员抢修'),
         (HUD, 'if(J.Stage==EPatchStage::Permission)Cmd(Body,J.RepairKits>0?TEXT("领用抢修包"):TEXT("柜内无抢修包"),TEXT("patch:authorize"),!P.Paused&&J.RepairKits>0);', '演练：领用抢修包 / 柜内无抢修包'),
         (HUD, 'if(!J.OperatorAtConsole&&J.Stage!=EPatchStage::Limited)Cmd(Body,TEXT("接手检修台"),TEXT("patch:take"),!P.Paused);', '演练：接手检修台'),
         (HUD, 'Cmd(Body,J.LockerView?TEXT("离开备件柜"):TEXT("查看备件柜"),TEXT("patch:locker"));', '演练：查看备件柜'),
         (HUD, 'return FString(J.OperatorAtConsole?TEXT("检修台已接手"):TEXT("轮机员到岗 · 等待授权"));', '演练：轮机员到岗 · 等待授权'),
         (HUD, 'if(J.Stage==EPatchStage::Isolated)Cmd(Body,TEXT("接通旁路"),TEXT("patch:bypass"),!P.Paused);', '演练：接通旁路'),
         (RT + 'Private/WayfarerDriveReadout326.h', 'Output<Capacity?TEXT("（配平）"):TEXT(""));', '分侧读数「（配平）」'),
         (RT + 'Private/WayfarerPursuit.cpp', 'Motors.Port=FMath::Lerp(Job.DamagedOutput,1.,.5);', '临修恢复一半损失'),
         (WB, 'Line(Mid,TEXT("设备"),30);', 'F3 维修页设备栏'),
         (WB, 'Row298(Mid,Starboard?TEXT("右推进"):TEXT("左推进"),WFUI226::DriveSideStatus(Data,Starboard),', '正式 F3 分侧读数（MAIN342）'),
         (WB, 'if(Issued)Stock+=TEXT(" · 已领 1 件");', '正式 F3 抢修包按柜内 / 已领分开'),
         (WB, 'NeedsStation=Pending&&(Issued||Kits>0||WFDriveDamage::HasFieldJob(Data));', '有件（柜内或手中）即指向诊断台'),
         (WB, 'else if(Pending)Row298(Right,TEXT("临修缺件"),TEXT("需 1 件抢修包"));', '缺件时「临修缺件 需 1 件抢修包」'),
         (WB, 'BenchAction(TEXT("drive:supply"),TEXT("查看港口补给")', '靠港缺件「查看港口补给」'),
         (WB, 'G.External?TEXT("进舱检修"):TEXT("离座检修")', '有件「离座检修」'),
         (SE, '{"rules",ArmedDrive?2:1}', '截击规则 2 才伤推进'),
         (SE, 'Make({{"kind","kit_install"},{"delta",0},', '正式抢修在旁路完成时扣件'),
         (RT + 'Private/WayfarerEconomy.cpp', 'if(Source==TEXT("issued")&&Issued)Issued=false;', '手中件装上即清零'),
         (RT + 'Private/WayfarerInteraction.cpp', 'else if(WFData::I(E,"repair_kits")>0)Consider(TEXT("kit_issue"));', '正式航次在实体备件柜领件'),
         (RT + 'Private/WayfarerSupply332Audit.inl', 'return Fail(TEXT("issued kit persisted across process"));', '已领件跨进程保存'),
         (RT + 'Private/WayfarerPursuit.cpp', '--Job.RepairKits;', '演练在授权时扣件'),
         (WB, 'if(!UI.Docked&&!Repair)continue;', '航行中 F3 只有「维修」'),
         (WB, 'Id!=EBench::Dock||UI.Docked,Id==Bench&&!ExtraServices,false,false,EBenchControl::Tab)];', '航行中「靠港 F2」不可用'),
         (WB, 'if(Key==EKeys::Enter&&Bench!=EBench::Helm){', 'F3 上 Enter 即主动作')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'm341-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
SA = EV + 'ShippingAcceptance/'
EQUIV = [('查看备件柜（柜内 1 件 / 空 / 取出）', [SA + '20261103-160022-playable273-locker1080-f4b447f9/locker-%s.png' % n for n in ('one', 'empty', 'pull')] +
          [SA + '20261103-130207-playable273-locker720-a177ec99/locker-%s.png' % n for n in ('one', 'empty', 'pull')], '现装演练实拍（左推进受损时）'),
         ('轮机员到岗 · 等待授权（演练面板）', [SA + '20261103-120013-playable273-patch1080-767e3c72/patch-station.png', SA + '20261103-120131-playable273-patch720-f7840875/patch-station.png'], '现装演练实拍'),
         ('领用后：接通应急旁路 → 限功运行', [SA + '20261103-120013-playable273-patch1080-767e3c72/patch-%s.png' % n for n in ('bypass', 'limited')] +
          [SA + '20261103-120131-playable273-patch720-f7840875/patch-%s.png' % n for n in ('bypass', 'limited')], '现装演练实拍'),
         ('驾驶座上的同一时刻（中弹、旁路、限功、赶上 / 错过接应）', [GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0/player/seat-F%d-%s.png' % (i, r) for i in (1, 2, 3, 4, 5) for r in ('720', '1080')], 'ART-COMBAT-06（演练，左推进）'),
         ('正式 F3（MAIN342）：航行中缺件 / 靠港有件 / 临修后', [SA + '20261104-105254-playable273-drivework1080-3f69e4e2/return-drive-%s.png' % n for n in ('damaged', 'equipped', 'patched')] +
          [SA + '20261104-104804-playable273-drivework720-547a7d2b/return-drive-%s.png' % n for n in ('damaged', 'equipped', 'patched')], '现装正式航次实拍，同一伤情（右推进 67%）'),
         ('再出航：受损 / 临修 / 彻修（条件样板）及 Ⅰ 委托对照', [U11 + 'staging-main340/player/%s-%s.png' % (k, r) for k in ('rd-damaged', 'rd-patched', 'rd-repaired', 'rd-damaged-low', 'rd-patched-low', 'rd-repaired-low') for r in ('720', '1080')],
          '规则收窄后逐字节不变，入口按原路径读取')]
for _, fl, _ in EQUIV:
    for f_ in fl: assert os.path.exists(rp(f_)), f_
NJ = EV + 'Emergency339/20261103-203814-663982/journey.json'; FP = EV + 'FieldPatch337/20261103-191223-409063/journey.json'
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-11-redepart-main341-review.json',
                DOC + 'ArtContracts/ART-UI-11-transit-r1-main341-review.json', NJ, FP} | {p + '/SHA256SUMS.txt' for p in PKGS}
                | {v['path'] for b in F['bases'].values() for v in b.values()} | {v['path'].replace('\\', '/').split('游戏/')[-1] for v in R['bases'].values()}
                | {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')}
                | {'Starship-Unreal-Lab/Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'} | {f_ for _, fl, _ in EQUIV for f_ in fl})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'm341_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cite = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
md = ['# 再出航修正与 F3 推进舱抢修 · 字段与出处（ART-UI-11 · staging-main341）', '',
      '依据：ArtRequests MAIN341「给 Claude」与 MAIN342「沿用 work-main341 …… 校验后冻结」，回执 `ART-UI-11-redepart-main341-review.json`（E341-01/02）与 `ART-UI-11-transit-r1-main341-review.json`（远望续运 r1 已收）。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包。', '',
      '**MAIN342 核准结论**：柜内 0、手中 1 仍可临修；Ⅱ级航次（和候选关闭）不会新增推进命中。F3 样板里的配平、派轮机员、领用、接手检修台、查看备件柜、接通旁路都是**演练专属**按钮（§3a）；正式 F3 现装为离座检修／返回航行台／查看港口补给（§5 实拍）。', '',
      '可点入口：`redepart-sample.html`（再出航六种情形）；`f3repair-sample.html`（F3 推进舱抢修）。', '',
      '## 1 再出航：E341-01 / E341-02', '',
      '| 情形 | 画面 | 条件 | 右栏 |', '|---|---|---|---|',
      '| 柜 0 手 1 | `player/rd-hand` | 演练档 FieldPatch337 的件况（买 1 件已领用，柜内空），伤情同食品航次；正式航次候选开、Ⅲ级 | 右推进 受损 67% 上限 170 m/s；备件柜 0 / 2；已领用 抢修包 1 件；不出缺件句 |',
      '| Ⅱ级 | `player/rd-tier2` | F1 航线选远望站，边境补给 Ⅱ 警戒（津贴 180，上限 1310 CR） | 只有「右推进 受损 67% 上限 170 m/s」 |',
      '| 候选关闭 | `player/rd-candidate-off` | `DriveDamageCandidate` 关闭，同一份Ⅲ委托 | 只有「右推进 受损 67% 上限 170 m/s」 |',
      '| 受损 / 临修 / 彻修 / Ⅰ 对照 | staging-main340 原图 | 彻修为条件样板（设计对照，非实测存档） | 新规则下逐字节不变，按原路径引用 |', '',
      '- **柜格只数柜内**（E341-01）：「备件柜」只取 `economy.repair_kits`；已领用的单列「已领用　抢修包 N 件」（`kit_issued`）。手中件或柜内件都能抢修（%s），正式抢修先用手中件（%s），所以柜 0 手 1 不出缺件句。柜容量按柜内加已领用（%s）。' % (cite['手中件或柜内件都能抢修'], cite['正式抢修先用手中件'], cite['柜容量按柜内 + 已领用']),
      '- **中弹提示的条件**（E341-02）：正式航次只在 `DriveDamageCandidate` 开启且Ⅲ级时生成推进命中（%s）。Ⅱ级或候选关闭时，截击不伤推进，右栏只写已有伤情和实际限速，不列备件柜、不出缺件句。Ⅰ 级无截击，不加行。' % cite['推进命中只在候选开且Ⅲ级'],
      '- **价格**：随船抢修包按港口当期一件工程配件的买价（%s）；未定的是船坞工时和彻修港供件价格。彻修状态是条件样板。' % cite['抢修包单价 = 当港一件工程配件买价'], '',
      '### 1a 核准（MAIN342，按现装规则重放，结果在 `m341-check.json`）', '',
      '| 状态 | 现装规则 | 结论 |', '|---|---|---|',
      '| 柜 0 手 1 | 手中件来自实体备件柜领用（%s），跨进程保存（%s）；`Allowed(drive_*)` 要求「已领或柜内 > 0」（%s）；F3 写「柜内 0 件 · 已领 1 件」（%s）并指向诊断台（%s）；工单 `source = issued`（%s）；旁路完成时扣件（%s），手中件清零（%s） | 可临修，装上后柜内 0、手中 0 |' % (
          cite['正式航次在实体备件柜领件'], cite['已领件跨进程保存'], cite['手中件或柜内件都能抢修'], cite['正式 F3 抢修包按柜内 / 已领分开'], cite['有件（柜内或手中）即指向诊断台'], cite['正式抢修先用手中件'], cite['正式抢修在旁路完成时扣件'], cite['手中件装上即清零']),
      '| 柜 0 手 0 | 同上规则不满足；F3 写「临修缺件 需 1 件抢修包」（%s），靠港给「查看港口补给」（%s） | 不能临修 |' % (cite['缺件时「临修缺件 需 1 件抢修包」'], cite['靠港缺件「查看港口补给」']),
      '| Ⅱ级 / 候选关闭 | 接单时 `ArmedDrive = DriveDamageCandidate && tier==3`（%s），否则截击规则为 1（%s），不伤推进 | 不新增推进命中；右栏只写已有伤情和限速（`rd-tier2`、`rd-candidate-off`） |' % (cite['推进命中只在候选开且Ⅲ级'], cite['截击规则 2 才伤推进']), '',
      '## 2 F3 推进舱抢修（演练命令提案；航行中，右推进中弹）', '',
      '本节画面里的按钮全部是演练专属命令（§3a），不是正式 F3 的现装按钮。', '',
      '| 步 | 画面 | 玩家看到 / 决定 | 主动作 | 其他动作 | 操作数 |', '|---|---|---|---|---|---|',
      '| 发现 | `player/f3-hit` | 中栏「右推进 受损 67%」「左推进 100%」「推进 限速 170」；右栏「右推进舱」、备件柜 1 / 2 | 派轮机员抢修 | 配平推力、接手检修台、查看备件柜 | — |',
      '| 配平 | `player/f3-trim` | 左推进「67%（配平）」，按钮变「恢复双机全推」 | 派轮机员抢修 | 恢复双机全推、接手检修台、查看备件柜 | 1 |',
      '| 查看备件 | 等价交付：备件柜实拍 | 柜内实物（1 件 / 空） | — | 离开（Esc） | 0 |',
      '| 轮机员到岗 | `player/f3-auth`（已配平）、`player/f3-auth-untrim` | 「轮机员到岗 · 等待授权」 | 领用抢修包 | 配平 / 恢复、接手检修台、查看备件柜 | +1（派人） |',
      '| 领用之后 | 等价交付：接通应急旁路、限功运行 | 隔离受损侧（短时 0%）→ 接通旁路 → 限功 | — | — | +1（领用），旁路 +1 |',
      '| 亲自处理 | 文字卡（无新画面） | 「检修台已接手」，到检修台领件、隔离、接通旁路 | — | Esc 返回 | 1 |',
      '| 无件 | `player/f3-nokit`、`player/f3-nokit-trim` | 「派轮机员抢修」置灰，旁边写「柜内和手中都没有抢修包，暂不能临修。」 | 配平推力 / 恢复双机全推 | 接手检修台、查看备件柜 | 1（配平） |', '',
      '- 操作数与现装演练同一路径相同：配平 1、派轮机员 1、领用 1、接通旁路 1；或接手检修台 1。查看备件柜和返回不计。没有加确认步骤。',
      '- 卡片只在别处看不出的状态写阶段行（「轮机员到岗 · 等待授权」）；配平看左推进读数和按钮，受损看中栏，不另行播报。',
      '- 本航次读数：右推进 0.6666（67%%），上限 170 m/s。临修后恢复一半损失（%s）：83%%、上限 175 m/s，破口仍在。' % cite['临修恢复一半损失'], '',
      '## 3 演练与正式航次的条件', '',
      '| 项 | 现装演练（追逐演练 · 推进舱抢修） | 正式航次 | 本样板 |', '|---|---|---|---|',
      '| 推进命中 | GP007 一发打进左推进 | 候选开且Ⅲ级才会生成（%s） | 用食品航次的右推进 67%% |' % cite['推进命中只在候选开且Ⅲ级'],
      '| 配平 | 「配平推力 / 恢复双机全推」（%s） | 未接入 | 用演练命令与文案，待接入 |' % cite['演练：配平推力 / 恢复双机全推'],
      '| 派轮机员 | 「派轮机员抢修」（%s）→「轮机员到岗 · 等待授权」（%s） | 未接入（正式抢修由玩家在检修工位做） | 用演练命令，待接入 |' % (cite['演练：派轮机员抢修'], cite['演练：轮机员到岗 · 等待授权']),
      '| 领件 | 「领用抢修包 / 柜内无抢修包」（%s） | 「抢修右推进」（%s），缺件时「缺抢修包」（%s） | 演练用语 |' % (cite['演练：领用抢修包 / 柜内无抢修包'], cite['正式动作「抢修右推进」'], cite['正式检修工位缺件时「缺抢修包」']),
      '| 亲自处理 | 「接手检修台」（%s） | 检修工位（E），抢修右推进 → 接通旁路 | 文字卡 |' % cite['演练：接手检修台'],
      '| 备件 | 演练柜 `RepairKits`，授权即扣（%s） | 柜内 `repair_kits` 与已领 `kit_issued` 分开（%s），旁路完成才扣（%s） | 柜 1 件 / 无件两例 |' % (cite['演练在授权时扣件'], cite['正式 F3 抢修包按柜内 / 已领分开'], cite['正式抢修在旁路完成时扣件']),
      '| F3 页面 | — | 航行中只有「维修」（%s），「靠港 F2」不可用（%s），Enter 即主动作（%s）；MAIN342 起设备栏分侧（%s），有件时工位为诊断台并给「离座检修」（%s），缺件时「临修缺件」（%s） | 样板画面早于 MAIN342，设备栏仍是「推进 限速 170」，正式样子以 §5 实拍为准 |' % (
          cite['航行中 F3 只有「维修」'], cite['航行中「靠港 F2」不可用'], cite['F3 上 Enter 即主动作'], cite['正式 F3 分侧读数（MAIN342）'], cite['有件「离座检修」'], cite['缺件时「临修缺件 需 1 件抢修包」']), '',
      '### 3a 演练专属操作（正式航次没有）', '',
      '| 按钮 | 现装命令 | 出现在 | 正式航次对应 |', '|---|---|---|---|',
      '| 配平推力 / 恢复双机全推 | `practice:balance` / `practice:fullthrust`（%s） | `f3-hit`、`f3-trim`、`f3-auth*`、`f3-nokit*` | 无 |' % cite['演练：配平推力 / 恢复双机全推'],
      '| 派轮机员抢修 | `patch:dispatch`（%s） | `f3-hit`、`f3-trim`、`f3-nokit*`（置灰） | 无（提案见 staging-main342） |' % cite['演练：派轮机员抢修'],
      '| 领用抢修包 / 柜内无抢修包 | `patch:authorize`（%s），授权即扣件（%s） | `f3-auth*` | 诊断台「抢修右推进」（%s）；手中件在实体备件柜领（%s） |' % (cite['演练：领用抢修包 / 柜内无抢修包'], cite['演练在授权时扣件'], cite['正式动作「抢修右推进」'], cite['正式航次在实体备件柜领件']),
      '| 接手检修台 | `patch:take`（%s） | 六个 F3 帧 | F3「离座检修」后到系统诊断台（%s） |' % (cite['演练：接手检修台'], cite['有件「离座检修」']),
      '| 查看备件柜 | `patch:locker`（%s） | 六个 F3 帧 | 走到实体备件柜 |' % cite['演练：查看备件柜'],
      '| 接通旁路 | `patch:bypass`（%s） | 引用实拍 | 诊断台「接通应急旁路」 |' % cite['演练：接通旁路'],
      '| 「轮机员到岗 · 等待授权」 | 演练阶段行（%s） | `f3-auth*` | 无 |' % cite['演练：轮机员到岗 · 等待授权'], '',
      '## 4 缺失的工程字段', '',
      '1. **F3 维修页的分侧行**：MAIN342 已装（%s、%s），本条关闭。' % (cite['正式 F3 分侧读数（MAIN342）'], cite['正式 F3 抢修包按柜内 / 已领分开']),
      '2. **配平与派轮机员**：只在演练（§3a）。正式货运「派轮机员抢修 → 玩家中途接管」的交互提案另交 `staging-main342`。',
      '3. **再出航右栏**（E341）：伤情行在「受限且航线有截击风险」时出；备件柜、已领用和缺件句只在「候选开且Ⅲ级」时出。', '',
      '## 5 已有等价交付（路径与 SHA256）', '', '| 时刻 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl] + ['',
      '## 核对（720p 与 1080p，含按键）', '', '`m341-check.json` %d 项全过：' % len(run),
      '- 再出航出帧 %d 项：新三例的行按规则出现；MAIN340 六帧逐字节不变；Ⅱ级报价（航线远望站）与固定航线各单相符；两档字串一致。' % RD['checks'],
      '- F3 出帧 %d 项：底图为现装 F3 实拍加补给页实拍的中右栏内部（两张实拍面板背景差 ≤ 4）；标签「靠港 F2」原位重建后改为不可用色；只改编辑过的控件；每帧一个主动作；卡片与原因都在按钮之上；两档字串一致。' % F3['checks'],
      '- 浏览器：再出航 %d 项、F3 %d 项。每张卡片与画面或引用实拍逐像素相同，热区就位、在卡内且互不重叠；按键：Tab 顺序、Enter 即主动作且按住只算一次、焦点在按钮上时 Enter 交给该按钮、Esc 从备件柜和文字卡返回；路径操作数：配平 + 派人 + 领用 = 3，派人 + 领用 = 2，接手 = 1，无件配平 = 1。' % (SR['checks'], SF['checks']),
      '- 核准 5 项（§1a）：柜 0 手 1、柜 0 手 0、柜 1 手 0、Ⅱ级 / 候选关闭按现装规则重放，并与再出航画面的出行条件一致。',
      '- %d 个冻结包逐字节完好；%d 处现装事实仍在源码中；ArtRequests 顶部为 MAIN342。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'main341-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN341 再出航修正与 F3 推进舱抢修（staging-main341）', '',
    '- `redepart-sample.html`：再出航六种情形（含 E341 三例；彻修为条件样板）。`f3repair-sample.html`：F3 推进舱抢修可点流程。',
    '- `player/`：新画面 × 720p / 1080p，无标注：`rd-hand`、`rd-tier2`、`rd-candidate-off`；`f3-hit`、`f3-trim`、`f3-auth`、`f3-auth-untrim`、`f3-nokit`、`f3-nokit-trim`。',
    '- MAIN342 核准：柜内 0、手中 1 仍可临修；Ⅱ级或候选关闭不新增推进命中（`main341-fields.md` §1a）。F3 帧上的按钮全部是演练专属（§3a）；正式 F3 以 drivework 实拍为准（§5）。',
    '- `m341-01-再出航修正与推进舱抢修.png`：审阅板。`main341-fields.md`：规则、核准、流程、演练专属操作、缺失字段、等价交付哈希、核对。',
    '- `data/`、`m341-check.json`、`inputs.json`、`source-main341/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'main341-fields.md': os.path.join(W, 'main341-fields.md'), 'redepart-sample.html': os.path.join(W, 'redepart-sample.html'),
         'f3repair-sample.html': os.path.join(W, 'f3repair-sample.html'), 'm341-01-再出航修正与推进舱抢修.png': os.path.join(W, 'm341-01-再出航修正与推进舱抢修.png'),
         'm341-check.json': os.path.join(W, 'm341-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/redepart.json': os.path.join(W, 'data', 'redepart.json'), 'data/redepart-states.json': os.path.join(W, 'data', 'redepart-states.json'),
         'data/f3repair.json': os.path.join(W, 'data', 'f3repair.json'), 'data/f3repair-states.json': os.path.join(W, 'data', 'f3repair-states.json'),
         'data/rd-check.json': os.path.join(W, 'rd-check.json'), 'data/f3-check.json': os.path.join(W, 'f3-check.json'),
         'data/rd-shots.json': os.path.join(W, 'shots-rd', 'rd-shots.json'), 'data/f3-shots.json': os.path.join(W, 'shots-f3', 'f3-shots.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main341/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main341 exists'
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
