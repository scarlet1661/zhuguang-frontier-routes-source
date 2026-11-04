# ART-UI-11 MAIN342 (Claude, 2026-11-04): freezes staging-main342 - the 正式货运「派轮机员抢修 → 玩家在隔离后接管」interaction proposal:
# four F3 decision frames x 720p / 1080p, five 系统诊断台 screens, the drill robot captures by path, one clickable entry, the field map
# (who reserves the one kit, when it is consumed, where a failed save resumes after a reload) and the states engineering must provide.
# Refuses if a check fails or the package exists. Usage: python tk_package.py <游戏 root> <ART-UI-11 dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-main342'); SRC = os.path.join(K, 'source-main342'); PKG = os.path.join(K, 'staging-main342')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'; DOC = 'Starship-Unreal-Lab/Docs/'
EV = 'Starship-Unreal-Lab/Automation/Evidence/'; SA = EV + 'ShippingAcceptance/'; U11 = GA + 'ART-UI-11-emergency-return-v1/'
J = lambda *p: json.load(open(os.path.join(W, *p), encoding='utf-8'))
TK, SH, T, DS = J('tk-check.json'), J('shots-tk', 'tk-shots.json'), J('data', 'takeover.json'), J('data', 'takeover-states.json')
run = {'frames and screens (%d) passed' % TK['checks']: TK['passed'], 'browser (%d) passed' % SH['checks']: SH['passed']}
_ar = open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read()
_top = _ar.split('## MAIN342')[0]
run['ArtRequests top is MAIN343 and asks to finish the work-main342 派轮机员 → 中途接管 proposal (read before freezing)'] = ('MAIN343' in [l for l in _ar.splitlines() if l.startswith('## MAIN')][0]
    and 'work-main342' in _top and '派轮机员抢修 → 玩家中途接管' in _top)
eq = {}
for key, v in SH['shots'].items():
    if v['img'] is None: continue
    shot = np.asarray(Image.open(os.path.join(W, 'shots-tk', v['file'])).convert('RGB')).astype(int); ref = np.asarray(Image.open(os.path.normpath(os.path.join(W, v['img']))).convert('RGB')).astype(int)
    if v['kind'] == 'dev':                                                     # the 1024 x 512 screen sits centred on the tier's card
        r = int(key.split('/')[0]); w = 1920 if r == 1080 else 1280; x0, y0 = (w - 1024) // 2, (r - 512) // 2; shot = shot[y0:y0 + 512, x0:x0 + 1024]
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every card equals its frame, screen or reference pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
PLAYER = sorted(os.listdir(os.path.join(W, 'player')))
run['player/ = 4 F3 frames x 2 + 5 诊断台 screens'] = PLAYER == sorted(['%s-%s.png' % (f_, r_) for f_ in T['states'] for r_ in ('720', '1080')] + ['%s.png' % k for k in T['device']])
PKGS = {U11 + 'staging-main341': 'ba8eb4a9', U11 + 'staging-main340': '3cd76311', U11 + 'staging-main339r1': '87af707a', GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0': ''}
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0]
    for l in open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()) for p, pre in PKGS.items())
SE, GP, WB = RT + 'WayfarerSession.cpp', RT + 'WayfarerGameplay.cpp', RT + 'WayfarerWorkbench298.inl'
CITES = [(SE, '{"source",B(M(D,"economy"),"kit_issued")?"issued":"cabinet"}', '开工即按来源预留一件'),
         (SE, 'return Failure(TEXT("该抢修包已预留给推进舱"));', '备件柜拒绝动预留件'),
         (SE, 'Make({{"kind","kit_install"},{"delta",0},', '旁路完成时扣件'),
         (SE, 'Set(Side,"capacity",FMath::Lerp(N(Side,"capacity"),1.,.5));', '临修恢复一半损失'),
         (SE, 'return Failure(TEXT("保存失败，本次操作未生效。"));', '存档失败提示'),
         (SE, 'return Commit(D,TEXT("推进已隔离，可接通旁路。"),TEXT("player"),TEXT("kit_supply"));', '隔离完成单独存档'),
         (SE, 'return Commit(D,TEXT("正在接通应急旁路。"),TEXT("player"),TEXT("kit_supply"));', '接通旁路单独存档'),
         (RT + 'WayfarerDriveDamage.cpp', 'if(S(Job,"side")==SideKey(Starboard)&&In(S(Job,"phase"),{"isolated","bypass"}))return 0.;', '隔离与接旁路时受损侧 0%'),
         (RT + 'WayfarerInterface226.cpp', 'Value+=Phase==TEXT("isolate")?TEXT(" · 正在隔离"):Phase==TEXT("isolated")?TEXT(" · 已隔离"):TEXT(" · 正在接通旁路");', '分侧读数阶段后缀'),
         (RT + 'WayfarerInterface226.cpp', 'if(!Broken){R.Status=B(Side,"patched")?TEXT("限功运行"):TEXT("推进受损");R.Warning=true;}', '诊断台状态'),
         (RT + 'WayfarerView.cpp', 'if(Id==TEXT("drive_bypass"))return TEXT("接通应急旁路");', '诊断台「接通应急旁路」'),
         (RT + 'WayfarerView.cpp', 'if(Id==TEXT("drive_retry"))return TEXT("重试保存");', '诊断台「重试保存」'),
         (GP, 'if(DrivePatchSeconds+1.e-8<(Phase==TEXT("isolate")?2.:4.))return;', '隔离 2 秒、接旁路 4 秒'),
         (GP, 'Session.ReadOnly||External||Seated||Cargo.Busy()||!StationInRange(TEXT("engineering")))return;', '计时要站在诊断台前'),
         (GP, 'DrivePatchSaveFailed=!Result.Ok;', '存档失败停在原阶段'),
         (GP, 'if(Result.Ok){DrivePatchSeconds=0.;DrivePatchSaveFailed=false;ClosePanel();}', '重试成功才前进'),
         (WB, 'NeedsStation=Pending&&(Issued||Kits>0||WFDriveDamage::HasFieldJob(Data));', '有工单时 F3 指向诊断台'),
         (WB, 'if(Issued)Stock+=TEXT(" · 已领 1 件");', 'F3 抢修包按柜内 / 已领'),
         (RT + 'WayfarerDevice226.h', 'Brush(State.Fault?TEXT("ui01.ChipFill"):TEXT("ui01.ChipFrame"),650,18,350,58,StatusInk);', '诊断台状态芯片'),
         (RT + 'WayfarerDevice226.h', 'Text(668,47,FString(State.Fault?TEXT("⊗ "):State.Warning?TEXT("⚠ "):TEXT("✓ "))+State.Status,36,State.Fault?Bg:Main,314);', '状态符号'),
         (RT + 'WayfarerCabinPresentation.cpp', 'Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));', '诊断台字体'),
         (RT + 'WayfarerPursuit.cpp', '--Job.RepairKits;', '演练授权即扣件'),
         (RT + 'WayfarerPursuit.cpp', 'Job.Stage=Job.OperatorAtConsole?EPatchStage::Isolated:EPatchStage::Bypassing;', '演练：无人接手时机器人直接接旁路'),
         (RT + 'WayfarerPursuit.cpp', 'if(Order==TEXT("take") && !Job.OperatorAtConsole){', '演练「接手检修台」')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqual': eq}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'm342-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
P1080, P720 = SA + '20261103-120013-playable273-patch1080-767e3c72/', SA + '20261103-120131-playable273-patch720-f7840875/'
D1080, D720 = SA + '20261104-105254-playable273-drivework1080-3f69e4e2/', SA + '20261104-104804-playable273-drivework720-547a7d2b/'
EQUIV = [('轮机员到岗 · 等待授权（机器人动作）', [P1080 + 'patch-station.png', P720 + 'patch-station.png'], '演练实拍，左推进'),
         ('轮机员隔离受损侧（机器人动作）', [P1080 + 'patch-midreach.png', P720 + 'patch-midreach.png'], '演练实拍，左推进'),
         ('轮机员接通旁路（不接手的路径）', [P1080 + 'patch-bypass.png', P720 + 'patch-bypass.png'], '演练实拍，左推进'),
         ('接手后机器人收回，台前「已隔离」', [P1080 + 'patch-stowed.png', P720 + 'patch-stowed.png'], '演练实拍：操作员在台、隔离完成、待接旁路'),
         ('F3 底图：靠港有件（柜内 1 件、工位、离座检修）', [D1080 + 'return-drive-equipped.png', D720 + 'return-drive-equipped.png'], '现装正式实拍，同一航次'),
         ('F3 临修后（柜内 0 件、83% · 临修）', [D1080 + 'return-drive-patched.png', D720 + 'return-drive-patched.png'], '现装正式实拍，同一航次'),
         ('F3 演练命令提案与核准（上一包）', [U11 + 'staging-main341/SHA256SUMS.txt'], 'MAIN341 / 342 冻结包')]
for _, fl, _ in EQUIV:
    for f_ in fl: assert os.path.exists(rp(f_)), f_
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', EV + 'DriveWork342/normal/visual-review.json'}
                | {p + '/SHA256SUMS.txt' for p in PKGS} | {f_ for _, fl, _ in EQUIV for f_ in fl}
                | {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')}
                | {GA + 'ART-UI-01-interface-rebuild-v1/staging-b1/textures/T_UI01_%s.png' % n for n in ('ChipFrame', 'DashFrame')})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'citedFacts': FOUND, 'generator': 'tk_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
fid = T['fidelity']
md = ['# 派轮机员抢修 → 隔离后接手 · 字段映射（ART-UI-11 · staging-main342，正式货运交互提案）', '',
      '依据：ArtRequests MAIN342「紧接着做正式货运「派轮机员抢修 → 玩家中途接管」交互提案」与 MAIN343「沿用 work-main342 做完；标出隔离前、隔离后和安装写盘成功时的负责人、件源、消耗点，覆盖保存失败重进」（表见 §0a）。开工和冻结前读过《玩家界面文案必读》。没有改 Unreal、存档或任何冻结包；MAIN341 / 342 前半（核准、演练专属标注）已冻结在 staging-main341。', '',
      '同一航次：现装 DriveWork342 实拍的石脊矿港停靠，右推进 0.6666（67%），上限 170 m/s，港口买到 1 件抢修包（柜内 1 件）。可点入口 `takeover-sample.html`；审阅板 `m342-01-派人抢修与接手.png`。', '',
      '## 0 三个问题的答案', '',
      '1. **谁占用同一份抢修包**：船上只有一份推进舱工单（`ship_drive.field_job`），它在开工时按来源预留一件（%s）：派人路径在「授权使用抢修包」时开工，自己修在「抢修右推进」时开工。接手只改工单的执行者，不再预留第二件；预留期间备件柜拒绝领出或归还这一件，现装已有提示「该抢修包已预留给推进舱」（%s）。' % (c['开工即按来源预留一件'], c['备件柜拒绝动预留件']),
      '2. **什么时候扣件**：只在旁路接通完成时扣一次（`kit_install`，%s），无论最后是轮机员还是你接完。授权、隔离、接手都不扣。演练不同：授权即扣（%s），本提案不照搬。' % (c['旁路完成时扣件'], c['演练授权即扣件']),
      '3. **失败重进回到哪一步**：每个阶段变化各存一次档（%s、%s）。旁路完成那次存档失败时件不扣、仍预留，台前给现装「1 重试保存」（%s、%s）；此时退出重进，读回上一次成功的存档「你接通旁路」：F3 写「0%% · 正在接通旁路」「柜内 1 件 · 已预留」，主动作「离座检修」，回台前再站 4 秒（%s），只扣一次。' % (
          c['隔离完成单独存档'], c['接通旁路单独存档'], c['存档失败停在原阶段'], c['诊断台「重试保存」'], c['隔离 2 秒、接旁路 4 秒']), '',
      '### 0a 负责人、件源、消耗点（MAIN343）', '',
      '| 时刻 | 负责人（工单执行者） | 件源 | 件的状态 | 消耗点 | 画面 |', '|---|---|---|---|---|---|',
      '| 派人后、授权前 | 无工单（轮机员在路上 / 在台待授权） | — | 柜内 1，未预留，备件柜照常可领 | — | `tk-choose`、`tk-auth` |',
      '| **隔离前**（授权后，正在隔离 2 秒） | 轮机员；此时接手 → 你，阶段不变，你站台继续隔离，再自己「接通应急旁路」 | 柜内（`cabinet`）：轮机员只用柜内件 | 柜内 1 · 已预留，备件柜拒绝领出 | 不扣 | 演练实拍 patch-midreach |',
      '| **隔离后**（已隔离 / 正在接通旁路） | 轮机员；接手 → 你，阶段退回「已隔离」，旁路由你重接 | 同一件 `cabinet` | 柜内 1 · 已预留 | 不扣 | `tk-robot`、`dv-takeover`、`dv-isolated`、`dv-bypass` |',
      '| **安装写盘成功**（旁路完成那次存档成功） | 写盘时的执行者（你或轮机员） | 同一件 | 柜内 0 | **扣一次**（`kit_install`） | `dv-done`、现装实拍 return-drive-patched |',
      '| 安装写盘失败 | 不变 | 同一件 | 柜内 1 · 已预留 | 不扣；「1 重试保存」成功才扣 | `dv-savefail` |',
      '| 失败后退出重进 | 读回「你接通旁路」：你 | 同一件 | 柜内 1 · 已预留 | 回台再站 4 秒，完成写盘成功时扣一次 | `tk-reload` → `dv-bypass` → `dv-done` |',
      '| 柜 0 手 1（只有手中件） | 你（派人置灰：「手中的抢修包需亲自装」） | 手中（`issued`，%s） | 已领 1 · 已预留，不能归还 | 安装写盘成功时扣，手中清零 | 现装自己修流程 |' % c['开工即按来源预留一件'], '',
      '## 1 流程（同一航次，接手路径 5 次操作）', '',
      '| 步 | 画面 | 玩家决定 / 看到 | 动作 | 抢修包 | 执行者 | 存档 |', '|---|---|---|---|---|---|---|',
      '| 1 | `player/tk-choose` | 右推进 67%，柜内 1 件：派人还是自己修 | **派轮机员抢修**（主）/ 离座检修 | 柜内 1 | — | — |',
      '| 2 | 演练实拍 patch-station | 轮机员到达诊断台 | 时间 | 柜内 1 | — | — |',
      '| 3 | `player/tk-auth` | 轮机员「已到诊断台」 | **授权使用抢修包**（主）/ 离座检修 | 柜内 1 · 已预留 | 轮机员 | ① 建工单、预留 |',
      '| 4 | 演练实拍 patch-midreach | 隔离：67% · 正在隔离 → 0% · 已隔离，上限 170 → 150 m/s | 时间 | 同上 | 轮机员 | ② 已隔离 |',
      '| 5 | `player/tk-robot` | 隔离后：0% · 正在接通旁路，轮机员「在诊断台作业」 | 离座接手（无主动作：不接手轮机员会做完） | 同上 | 轮机员 | ③ 接旁路 |',
      '| 6 | `player/dv-takeover` | 诊断台：轮机员作业中 | **1 接手抢修**（标签「旁路由你重接」） | 同上 | → 你 | ④ 接手（退回已隔离） |',
      '| 7 | 演练实拍 patch-stowed | 机器人收回，台前「已隔离」 | 时间 | 同上 | 你 | — |',
      '| 8 | `player/dv-isolated` | 0% · 已隔离 | **1 接通应急旁路**（现装） | 同上 | 你 | ⑤ 接旁路 |',
      '| 9 | `player/dv-bypass` | 站在台前 4 秒 | — | 同上 | 你 | — |',
      '| 10 | `player/dv-done` | 限功运行：83% · 临修，上限 175 m/s | Esc 离开 | **柜内 0（扣一次）** | — | ⑥ 完成 |',
      '| 11 | 现装实拍 return-drive-patched | F3：柜内 0 件，临修后彻修 启明港船坞 | — | 柜内 0 | — | — |', '',
      '- 不接手：5 之后轮机员自己接完（演练实拍 patch-bypass），同样在完成时扣一次；操作数 2（派人、授权）。自己修照现装：离座检修、抢修右推进、接通应急旁路，操作数 3。',
      '- 接手后阶段退回「已隔离」并由你重接旁路：一条旁路只有一个执行者，计时不跨人接续。演练中操作员在台时机器人隔离完停在「已隔离」（%s），本提案沿用这一停点。' % c['演练：无人接手时机器人直接接旁路'],
      '- 读数：隔离与接旁路期间受损侧为 0%%（%s），上限 150 m/s；临修恢复一半损失（%s）。分侧后缀照现装（%s）。' % (c['隔离与接旁路时受损侧 0%'], c['临修恢复一半损失'], c['分侧读数阶段后缀']), '',
      '## 2 存档失败与重进', '',
      '| 失败的存档 | 屏上 | 件 | 退出重进后 |', '|---|---|---|---|',
      '| ① 授权 | 提示「保存失败，本次操作未生效。」（%s），仍是「授权使用抢修包」 | 未预留 | 回到 `tk-auth` 前的状态：轮机员在台、待授权 |' % c['存档失败提示'],
      '| ②③ 轮机员的阶段 | 轮机员停在原阶段并重试 | 预留 | 读回最近成功的阶段，轮机员回台继续（待工程：轮机员执行者的读档恢复） |',
      '| ④ 接手 | 「1 接手抢修」仍在 | 预留 | 工单仍记轮机员，`tk-robot` |',
      '| ⑤ 你接旁路 | 「1 接通应急旁路」仍在 | 预留 | 已隔离，`dv-isolated` |',
      '| ⑥ 完成 | **`dv-savefail`：「1 重试保存」**；重试成功才扣件（%s） | 未扣、仍预留 | **`tk-reload`**：正在接通旁路、柜内 1 件 · 已预留，离座检修 → 再站 4 秒 → 扣一次 |' % c['重试成功才前进'], '',
      '## 3 字段映射（画面上每一处读数从哪来）', '',
      '| 画面 | 位置 | 字串 | 出处 |', '|---|---|---|---|',
      '| F3 | 中栏 右推进 | 67%% / 0%% · 正在接通旁路 | 现装 `WFUI226::DriveSideStatus`（%s） |' % c['分侧读数阶段后缀'],
      '| F3 | 中栏 抢修包 | 柜内 1 件 / 柜内 1 件 · 已预留 | 现装 Stock（%s）+ **提案后缀「· 已预留」**（工单 `source = cabinet` 时） |' % c['F3 抢修包按柜内 / 已领'],
      '| F3 | 右栏 工位 | 维修区 · 系统诊断台 | 现装（%s） |' % c['有工单时 F3 指向诊断台'],
      '| F3 | 右栏 轮机员 | 已到诊断台 / 在诊断台作业 | **提案**：工单执行者为轮机员时一行，只写人在哪，做什么看推进读数 |',
      '| F3 | 按钮 | 派轮机员抢修、授权使用抢修包、离座接手 | **提案**（现装只在演练有派人和授权） |',
      '| F3 | 按钮 | 离座检修 | 现装（`interact`） |',
      '| 诊断台 | 标题、状态 | 系统诊断台、⚠ 推进受损 / 限功运行 | 现装（%s、%s） |' % (c['诊断台状态'], c['诊断台状态芯片']),
      '| 诊断台 | 行 供电检查 / 右推进 | 已完成；分侧读数 | 现装 |',
      '| 诊断台 | 行 抢修包 / 轮机员 | 柜内 1 件 · 已预留；作业中 | **提案** |',
      '| 诊断台 | 动作 | 1 接手抢修（旁路由你重接） | **提案** |',
      '| 诊断台 | 动作 | 1 接通应急旁路、1 重试保存 | 现装（%s、%s） |' % (c['诊断台「接通应急旁路」'], c['诊断台「重试保存」']), '',
      '## 4 待工程提供的状态（单列）', '',
      '1. `ship_drive.field_job.actor`：`engineer` / `player`，随阶段一起存档；读档后轮机员执行者回台继续。',
      '2. 派人与授权：「派轮机员抢修」（无工单、不预留）→ 到岗 →「授权使用抢修包」（建工单、按来源预留）。柜内无件、只有手中件时，派人置灰并在旁写「手中的抢修包需亲自装」，主动作改为「离座检修」。',
      '3. 接手：诊断台动作 `drive_takeover`「接手抢修」，存档后执行者改为 `player`、阶段置回 `isolated`、轮机员收回。',
      '4. 显示：F3 抢修包值在有工单时加「· 已预留」；诊断台加行「抢修包」「轮机员」（有工单时）。',
      '5. 机器人：正式航次复用演练的到岗、隔离、接旁路、收回动作（演练实拍见 §5）。',
      '6. **状态符号字形**：诊断台状态写「⚠ / ⊗ / ✓ + 状态」（%s），字体是 HarmonyOS Sans 合成字体（%s），三种重量都不含这三个符号；Shipping 的 LastResort 字体里这三个码位是「杂项符号」占位方框。样板用 Segoe UI Symbol 画了 ⚠。请实拍诊断台确认；若是方框，给合成字体加符号回退或改用图标。' % (c['状态符号'], c['诊断台字体']),
      '7. **诊断台取景**：没有正式航次站在诊断台前的实拍，诊断台屏按现装 1024 × 512 渲染目标画（两档相同，样板居中显示）。请在验收时补 720p / 1080p 台前取景。', '',
      '## 5 已有等价交付（路径与 SHA256）', '', '| 时刻 | 文件 | SHA256 | 说明 |', '|---|---|---|---|'] + [
      '| %s | `%s` | `%s` | %s |' % (m, f_, sha(rp(f_)), note) for m, fl, note in EQUIV for f_ in fl] + ['',
      '## 核对（720p 与 1080p，含按键）', '', '`m342-check.json` %d 项全过：' % len(run),
      '- 出帧 %d 项：F3 底图为 Codex 审过的实拍（SHA 与 visual-review.json 一致）；实拍上每个原字串原位重建（字重、字号、笔位按像素残差，1080p 最差 %.2f、720p 最差 %.2f），新字与原字同字体、右对齐同一边、同一行距（1080p %d px、720p %d px）；只改动编辑过的字串与按钮；两档字串一致；诊断台屏行不越格、不压动作分隔线。' % (
          TK['checks'], max(v['meanAbsResidual'] for k_, v in fid['1080'].items() if k_ != 'rowPitchPx'), max(v['meanAbsResidual'] for k_, v in fid['720'].items() if k_ != 'rowPitchPx'), fid['1080']['rowPitchPx'], fid['720']['rowPitchPx']),
      '- 浏览器 %d 项：每张卡与画面、屏或引用实拍逐像素相同，热区就位、在卡内且互不重叠；接手路径 5 次操作、授权时预留、完成时只扣一次；完成存档失败后重试只扣一次；失败后退出重进回到「正在接通旁路」、同一件仍预留、只扣一次；不接手 2 次操作；按住 Enter 只派一次；Tab 顺序；轮机员作业时 Enter 无主动作。' % SH['checks'],
      '- %d 个冻结包逐字节完好；%d 处现装事实仍在源码中；ArtRequests 顶部为 MAIN342。' % (len(PKGS), len(CITES))]
open(os.path.join(W, 'takeover-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · MAIN342 派轮机员抢修 → 隔离后接手（staging-main342，正式货运交互提案）', '',
    '- `takeover-sample.html`：可点样板（卡外可注入一次存档失败、退出重进）。',
    '- `player/`：无标注玩家图。F3 决策帧 × 720p / 1080p：`tk-choose`、`tk-auth`、`tk-robot`、`tk-reload`；系统诊断台屏（1024 × 512，两档相同）：`dv-takeover`、`dv-isolated`、`dv-bypass`、`dv-savefail`、`dv-done`。',
    '- 机器人动作与临修后 F3 照用实拍（路径与 SHA 见 `takeover-fields.md` §5）。',
    '- `m342-01-派人抢修与接手.png`：审阅板。`takeover-fields.md`：三个问题的答案、流程、存档失败表、字段映射、待工程状态、等价交付、核对。',
    '- `data/`、`m342-check.json`、`inputs.json`、`source-main342/`。', '', '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'takeover-fields.md': os.path.join(W, 'takeover-fields.md'), 'takeover-sample.html': os.path.join(W, 'takeover-sample.html'),
         'm342-01-派人抢修与接手.png': os.path.join(W, 'm342-01-派人抢修与接手.png'), 'm342-check.json': os.path.join(W, 'm342-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/takeover.json': os.path.join(W, 'data', 'takeover.json'), 'data/takeover-states.json': os.path.join(W, 'data', 'takeover-states.json'),
         'data/tk-check.json': os.path.join(W, 'tk-check.json'), 'data/tk-shots.json': os.path.join(W, 'shots-tk', 'tk-shots.json')}
for n in PLAYER: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-main342/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-main342 exists'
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
