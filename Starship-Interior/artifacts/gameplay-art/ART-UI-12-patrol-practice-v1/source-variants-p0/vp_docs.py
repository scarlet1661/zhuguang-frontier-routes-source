# ART-UI-12 remaining variants (Claude): writes record-variants-p0.md, data/slate-params.json (layout changes only) and data/citations.json
# from the spec, the sample data, shots.json and checks.json. Every file:line in the record (and in the spec's derivations) is a citation
# that vp_package.py re-finds before freezing.
# Usage: python vp_docs.py <游戏 root> <source dir> <work dir>
import sys, os, json, hashlib
ROOT, SRC, W = sys.argv[1:4]
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SP = J(SRC, "vp_spec.json"); DA = J(W, "data", "variants-data.json"); SH = J(W, "shots", "shots.json"); CK = J(W, "data", "checks.json")
P = "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/"
H, N, PC, PH, G, U, UH = (P + "Private/WayfarerClientHUD.cpp", P + "Private/WayfarerPracticeHUD393.inl", P + "Private/WayfarerPracticePresentation.cpp",
    P + "Public/WayfarerPracticePresentation.h", P + "Private/WayfarerGameRuntime.cpp", P + "Private/WayfarerPursuit.cpp", P + "Public/WayfarerPursuit.h")
CITE = [
 (H, 756, 'if(Engines.FirstShot==WFPursuit::EResult::ShieldStop)return FString(TEXT("艉盾截住来弹"));'),
 (H, 757, 'return FString(P.Run.Incoming.Fired?TEXT("来弹"):TEXT("向巡逻区脱离"));'),
 (H, 763, 'if(!P.Run.Protection.Equipped)return FString(TEXT("弹丸击中船体"));'),
 (H, 777, 'return FString(Part)+(P.Run.Protection.Through>0.?TEXT("被击穿"):TEXT("受击"));'),
 (H, 779, 'case WFPursuit::EResult::ClearPass:return FString(TEXT("已避开来弹"));'),
 (H, 781, 'case WFPursuit::EResult::Patrol:return FString(TEXT("已进入巡逻区"));'),
 (H, 782, 'case WFPursuit::EResult::LostContact:return FString(TEXT("截击艇已放弃搜索"));'),
 (H, 783, 'case WFPursuit::EResult::Intercepted:return FString(TEXT("已被截住"));'),
 (H, 784, 'P.Run.Gun.BreakRemaining>0?TEXT("追兵转向"):P.Auto?TEXT("导航规避"):TEXT("手动飞行")'),
 (H, 791, 'WFDriveReadout::Side(TEXT("左推"),Engines.Port,Engines)'),
 (H, 796, 'FString Line=FString::Printf(TEXT("艉盾 %.0f%%"),100.*S.Charge);'),
 (H, 797, 'if(S.Plate!=WFPursuit::EPlate::None)return Line+FString::Printf(TEXT("　余甲 %.0f%%"),100.*S.PlateIntegrity);'),
 (H, 799, 'P.Run.Incoming.Fired?TEXT("　来弹"):P.Broadside?TEXT("　转舷中"):TEXT("　舰尾迎敌")'),
 (H, 803, 'P.StrafeRemaining>0?TEXT("侧推中"):P.Run.Incoming.Fired?TEXT("来弹"):P.Run.Incoming.Held>0?TEXT("敌炮已对准"):TEXT("敌艇展开炮架")'),
 (H, 806, 'const TCHAR* State=!Gun.Authorized?TEXT("停火"):Gun.Ammo==0?TEXT("弹药耗尽"):!Gun.Arc?TEXT("射界受限"):!Gun.OnAim?TEXT("转炮中"):TEXT("自由射击");'),
 (H, 807, 'return FString::Printf(TEXT("背炮 · %s　余弹 %d"),State,Gun.Ammo);'),
 (H, 809, 'TEXT("距保护区 %.2f km"),FMath::Max(0.,FVector::Dist(P.Run.Hauler.Position,P.Field.Patrol.GetValue())-P.Field.PatrolRadius)/1000.'),
 (H, 828, 'Cmd(Body,TEXT("配平推力"),TEXT("practice:balance")'),
 (H, 830, 'Cmd(Body,TEXT("推进舱抢修"),TEXT("practice:patch"));'),
 (H, 831, 'Cmd(Body,TEXT("无盾重试"),TEXT("practice:limp"));'),
 (H, 832, 'Cmd(Body,TEXT("带盾对照"),TEXT("practice:escort"));'),
 (H, 835, 'Cmd(Body,TEXT("艉盾迎弹"),TEXT("practice:turnaft")'),
 (H, 837, 'Cmd(Body,TEXT("满电重试"),TEXT("practice:shield"));'),
 (H, 838, 'Cmd(Body,TEXT("低电量重试"),TEXT("practice:reserve"));'),
 (H, 839, 'Cmd(Body,TEXT("其他演练"),TEXT("practice:light"));'),
 (H, 841, 'TPair<FString,FString>(TEXT("轻载"),TEXT("light"))'),
 (H, 843, 'if(Runtime->PursuitPractice->Run.Incoming.Enabled)Cmd(Body,TEXT("侧推规避"),TEXT("practice:evade"));'),
 (H, 844, 'if(Runtime->PursuitPractice->Profile==TEXT("defend"))Cmd(Body,TEXT("切换开火许可"),TEXT("practice:permit"));'),
 (H, 846, 'Cmd(Body,TEXT("暂停／继续"),TEXT("practice:pause"));Cmd(Body,TEXT("返回开始界面"),TEXT("practice:back"));'),
 (N, 2, '// Only light/shield/limp use this layout; the other eight profiles are unchanged.'),
 (N, 10, 'return FString::Printf(TEXT("legacy393-%d-%d-%d-%d-%d-%d"),int(S.Pane),int(S.Phase),S.Broadside,'),
 (N, 20, 'return S.IncomingFired&&S.Propulsion->FirstShot==WFPursuit::EResult::Pursuing?TEXT("来弹"):TEXT("向接应区脱离");'),
 (N, 24, 'return S.Auto?TEXT("导航规避"):TEXT("手动飞行");'),
 (N, 32, 'case EResult::Patrol:return TEXT("已进入接应区");'),
 (N, 40, 'if(!PracticeView393.Shield.IsSet())return TEXT("弹丸击中船体");'),
 (N, 57, 'if(R==EResult::Patrol||R==EResult::LostContact||R==EResult::ShieldStop)return WFBenchColor::Good;'),
 (N, 84, 'TEXT("%.2f km　%s %.0f m/s")'),
 (N, 91, 'if(S.Pane!=EPane::Light&&S.Phase!=EPhase::Result){'),
 (N, 104, 'if(S.Pane==EPane::Light)Options={{TEXT("full"),TEXT("满载直逃")}'),
 (N, 105, 'else if(S.Pane==EPane::Shield)Options={{TEXT("reserve"),TEXT("低电量重试")}};'),
 (N, 106, 'else Options={{TEXT("patch"),TEXT("推进舱抢修")},{TEXT("escort"),TEXT("带盾对照")}};'),
 (N, 119, 'S.Pane==EPane::Light?PatchEmpty387(144):PatchButton387(TEXT("practice:light"),TEXT("其他演练"),144)'),
 (N, 122, 'PatchPanel387(Page,560,(Paused?230:139)+57*Rows)'),
 (PC, 21, 'if(P.Profile==TEXT("light"))S.Pane=EPane::Light;'),
 (PC, 22, 'else if(P.Profile==TEXT("shield")&&P.Run.Protection.Equipped)S.Pane=EPane::Shield;'),
 (PC, 23, 'else if(P.Profile==TEXT("limp")&&P.Run.TwinDrive.IsSet())S.Pane=EPane::Limp;'),
 (PC, 26, 'S.RestartCommand=TEXT("practice:")+P.Profile;'),
 (PH, 8, 'enum class EPane : uint8 { Unsupported, Light, Shield, Limp };'),
 (PH, 42, 'TArray<FAction,TInlineAllocator<2>> Actions;'),
 (G, 131, 'if(Command==TEXT("practice:pause")||Command==TEXT("pause")){PursuitPractice->Paused=!PursuitPractice->Paused;return;}'),
 (G, 134, 'if(P.Run.Protection.Equipped&&!P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing){'),
 (G, 149, 'if(P.Run.TwinDrive.IsSet()&&!P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing)'),
 (G, 153, 'if(Command==TEXT("practice:evade")){PursuitPractice->Evade();return;}'),
 (G, 155, 'if(PursuitPractice->Profile==TEXT("defend")&&!PursuitPractice->Paused&&PursuitPractice->Run.Result==WFPursuit::EResult::Pursuing)'),
 (G, 156, 'PursuitPractice->Run.Gun.Authorized=!PursuitPractice->Run.Gun.Authorized;'),
 (G, 159, 'if(Command.StartsWith(TEXT("practice:")))StartPursuitPractice(Command.Mid(9));'),
 (U, 9, 'return {FMath::Lerp(5., 2., Load)*Health, FMath::Lerp(150., 120., Load)*FMath::Lerp(2./3., 1., Health)};'),
 (U, 93, 'G.BreakVelocity=Side*125.;G.BreakRemaining=12.;++G.Breaks;break;'),
 (U, 121, 'if(W.Held+1.e-8<1.5)return;'),
 (U, 122, 'W.Fired=true;W.Launch=Muzzle;'),
 (U, 176, 'Protection.Absorbed=FMath::Min(1.,Protection.Charge);'),
 (U, 181, 'Run.Result=EResult::ShieldStop;return;'),
 (U, 203, 'const double PlateBudget=Struck->Plate!=EPlate::None?.65:Protection.Plate==EPlate::Stern?.9:1.2;'),
 (U, 207, 'Protection.Through=Remaining-Stopped;'),
 (U, 219, 'Run.Result=EResult::HullHit;return;'),
 (U, 221, 'if(To.Dot(To-From)>0||Shot.Remaining<=0.)Run.Result=EResult::ClearPass;'),
 (U, 275, 'Move(Run.Raider, Correction, {3.,125.}, Field, 7.);'),
 (U, 297, 'Run.TwinDrive->FirstShot=Run.Result;'),
 (U, 311, 'Run.Result = EResult::Patrol;'),
 (U, 320, 'Run.Result = EResult::LostContact;'),
 (U, 327, 'if (!Run.Incoming.Enabled && Run.InFiringSolution >= 2.) Run.Result = EResult::Intercepted;'),
 (U, 333, 'Drive=Hauler(Name==TEXT("light") ? 0. : 1., Damaged ? .5 : 1.);'),
 (U, 335, 'Run.Gun.Authorized=Name==TEXT("defend");'),
 (U, 336, 'Run.Protection.Equipped=Name==TEXT("shield")||Name==TEXT("reserve");'),
 (U, 337, 'Run.Protection.Charge=Name==TEXT("reserve")?.45:1.;'),
 (U, 340, 'Run.Protection.Equipped=Name==TEXT("escort");'),
 (U, 344, 'Run.Incoming.Enabled=Name==TEXT("incoming")||Run.Protection.Equipped||Run.TwinDrive.IsSet();'),
 (U, 345, 'if (Name==TEXT("patrol")) Field.Patrol=FVector(3400,350,60);'),
 (U, 390, 'if(!Run.Incoming.Enabled||Paused||Run.Result!=EResult::Pursuing||StrafeRemaining>0)return;'),
 (U, 391, 'StrafeDirection=Heading.Quaternion().GetRightVector();StrafeRemaining=5.;'),
 (UH, 18, 'double PatrolRadius = 250;'),
 (UH, 22, 'bool Authorized=false, Arc=false, OnAim=false;'),
 (UH, 23, 'int32 Ammo=18, Fired=0, Hits=0, Breaks=0;'),
]
def cite(f, *ls):
    for l in ls: assert any(x[0] == f and x[1] == l for x in CITE), ("uncited", f, l)
    return f.split("/")[-1] + ":" + "、".join(str(l) for l in ls)
json.dump([{"file": f, "line": l, "needle": n} for f, l, n in CITE], open(os.path.join(W, "data", "citations.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
shots = {s: sha(os.path.join(W, "shots", s)) for s in SH["shots"]}
inst = DA["installed"]
ref = lambda r: "Review393 `%s.png`（720 %s／1080 %s）" % (r, inst[r]["720"]["sha256"][:8], inst[r]["1080"]["sha256"][:8])   # json keys are strings
img = lambda sid: "新图 `shots/720/%s.png` %s／`shots/1080/%s.png` %s" % (sid, shots["720/%s.png" % sid][:8], sid, shots["1080/%s.png" % sid][:8])
rows_of = lambda d: -(-len([z for z in SP["listDrills"] if z[1] != SP["drills"][d]["restart"]] if SP["drills"][d]["kind"] in ("list", "defend", "incoming") else SP["drills"][d]["zone"]) // 3)
cnt = CK["counts"]
lines = []; w = lines.append
w("# ART-UI-12 其余七种演练紧凑界面候选（MAIN393／394／395）\n")
w("CPU 设计候选：只做差异，没有接 Unreal、没有运行客户端，`installed`／`unrealVerified`／`gpuVerified` 均为 false。清单 5 · NEED-05。接口按 `Docs/ArtContracts/ART-UI-12-remaining-variants-main393.json`；版式沿用已装 MAIN393（`WayfarerPracticeHUD393.inl`）。Review393 回执没有作者阻断，`candidate-legacy-p0` 冻结未动。相同版式直接引用 Review393 原图（索引 %s，复制 0 张）。\n" % DA["index"]["sha256"][:8])
w("## 一、结论\n")
w("- **四个版式族**：A 轻载式（满载直逃、推进受损、巡逻接应）；B 艉盾式（低电量艉盾）；C 双推进式（带盾脱离）；D 列表式加一个现有动作（满载自卫、来弹规避）。")
w("- **A、B、C 与已装版式相同，只交绑定**。差异只有两处：巡逻接应在状态行加「距接应区 x km」；带盾脱离首发被艉盾截住后，状态行显示「艉盾截住来弹」。")
w("- **D 族**：满载自卫的状态行是背炮状态，读数是余弹和间距／拉开，动作「切换开火许可」。来弹规避的状态行是来弹状态，动作「侧推规避」；敌炮对准或来弹时它亮琥珀，侧推中置灰。两者都放在已装的第一动作列。")
w("- 旧窗格的入口全部保留：列表式演练的暂停／结果卡列出其余 7 个列表演练；低电量艉盾有「满电重试」；带盾脱离有「推进舱抢修」「无盾重试」。三个出口与已装位置相同；结果优先于暂停；暂停时动作置灰，结果时不画。")
w("- **代表图**：每档 %d 张（每族最多 3 张），共 %d 张，都画在 CPU 中性底板上（这七种没有同版实拍）。其余状态用数据和输入断言覆盖：样板 %d 项，失败 %d。" % (len(SH["shots"]) // 2, len(SH["shots"]), CK["checks"], len(CK["failures"])))
w("- **只读适配器缺口**：见第四节；七种都还没接，字段在 FPractice 里都有，没有缺失的玩法数据。\n")
w("## 二、版式族与代表状态\n")
w("「新图」是本包的 CPU 中性底板设计图；「Review393」是已装同族版式的实拍，按路径和 SHA 引用。\n")
w("| 族 | 演练 | 套用 | 进行中 | 暂停 | 结束 |\n|---|---|---|---|---|---|")
w("| A | 满载直逃、推进受损、巡逻接应 | 轻载 | %s（巡逻接应：%s） | %s | %s |" % (ref("light-start"), img("patrol-running"), ref("light-paused"), ref("light-result")))
w("| B | 低电量艉盾 | 艉盾 | %s | %s | %s |" % (ref("shield-start"), ref("shield-paused"), ref("shield-result")))
w("| C | 带盾脱离 | 带伤脱离 | %s；%s | %s | %s |" % (ref("limp-start"), img("escort-shieldstop"), ref("limp-paused"), ref("limp-result")))
w("| D | 满载自卫、来弹规避 | 轻载卡片＋已装动作列 | %s；%s | %s | %s（结果卡与轻载相同，只有结果文字不同） |" % (img("defend-running"), img("incoming-aimed"), img("defend-paused"), ref("light-result")))
w("")
w("## 三、字段／命令／守卫差异\n")
w("只列与已装 light／shield／limp 不同的绑定；字体、颜色、尺寸、出口和输入保护全部沿用。\n")
w("| 演练 | 状态行 | 读数 | 动作与守卫 | 暂停／结果卡 | 结果 | 旧窗格出处 |\n|---|---|---|---|---|---|---|")
for r in [
 ("满载直逃", "导航规避／手动飞行（同轻载）", "间距、拉开／逼近（同轻载）", "无", "其余 7 个列表演练（含轻载）；中间出口空", "已被截住（Loss）；截击艇已放弃搜索（Good）", cite(H, 784, 841)),
 ("推进受损", "同满载直逃", "同满载直逃", "无", "同满载直逃", "同满载直逃", cite(H, 784, 841)),
 ("巡逻接应", "同一行：「导航规避　距接应区 3.17 km」（手动时为「手动飞行」）", "同轻载", "无", "同满载直逃", "已进入接应区（Good）；已被截住；截击艇已放弃搜索", cite(H, 809, 781)),
 ("低电量艉盾", "同艉盾", "「艉盾 45%」；受击后「余甲 x%」", "同艉盾：转舷迎弹↔艉盾迎弹，" + cite(G, 134), "满电重试；其他演练", "艉甲受击／被击穿（Loss）", cite(H, 796, 797, 837, 838)),
 ("带盾脱离", "同带伤脱离，另加「艉盾截住来弹」（首发被截住后）", "同带伤脱离", "同带伤脱离：配平推力↔恢复双机全推，" + cite(G, 149), "推进舱抢修、无盾重试；其他演练", "已进入接应区／错过接应区／已被截住", cite(H, 756, 828, 830, 831)),
 ("满载自卫", "停火／弹药耗尽／射界受限／转炮中／自由射击", "「余弹 18」＋间距、拉开", "切换开火许可：`practice:permit`，defend && !Paused && Pursuing（" + cite(G, 155, 156) + "）；不亮琥珀", "其余 7 个列表演练；中间出口空", "截击艇已放弃搜索（Good）；已被截住（Loss）", cite(H, 806, 807, 844)),
 ("来弹规避", "敌艇展开炮架／敌炮已对准／来弹（Loss）／侧推中", "间距、拉开", "侧推规避：`practice:evade`，Incoming.Enabled && !Paused && Pursuing && 未在侧推（" + cite(G, 153) + "、" + cite(U, 390) + "）；敌炮已对准或来弹时琥珀", "其余 7 个列表演练；中间出口空", "弹丸击中船体（Loss）；已避开来弹（Good，本演练目标）", cite(H, 803, 843, 763)),
]: w("| %s |" % " | ".join(r))
w("\n- 结果颜色沿已装映射（%s）；唯一差异是来弹规避的「已避开来弹」按本演练目标用 Good，已装统一映射为正文色。" % cite(N, 57))
w("- 文案统一为接应区：「距保护区」→「距接应区」，「已进入巡逻区」→「已进入接应区」（%s），带盾脱离沿用已装「向接应区脱离」（%s）。" % (cite(N, 32), cite(N, 20)))
w("- 满载自卫的状态行由背炮状态占用，旧窗格模式位的「追兵转向」（%s）不再单列；截击艇被迫转向时，读数会转为「拉开」（%s）。\n" % (cite(H, 784), cite(U, 93)))
w("## 四、只读适配器与 HUD393 的缺口\n")
w("字段在 FPractice 里都有；缺的是 MAIN392 适配器与 HUD393 的绑定。\n")
w("| 位置 | 现状 | 需要 | 用在 |\n|---|---|---|---|")
for r in [
 (cite(PC, 21, 22, 23) + "、" + cite(PH, 8), "只认 light／shield／limp", "full／damaged／patrol／defend／incoming 走列表式；reserve 走艉盾式；escort 走双推进式", "全部七种"),
 ("FSnapshot（" + cite(PH, 42) + " 等）", "无接应区距离", "ZoneDistanceM：拖船到 Field.Patrol 的距离减 PatrolRadius，不小于 0（" + cite(H, 809) + "、" + cite(UH, 18) + "）", "巡逻接应状态行"),
 ("FSnapshot", "无背炮字段", "Gun.Authorized、Ammo、Arc、OnAim（" + cite(H, 806) + "、" + cite(UH, 22, 23) + "）；Actions 加 practice:permit", "满载自卫状态行、读数、动作"),
 ("FSnapshot", "无侧推与对准计时", "StrafeRemaining、Incoming.Held（" + cite(H, 803) + "、" + cite(U, 121) + "）；Actions 加 practice:evade（未在侧推时可用）", "来弹规避状态行、动作可用与琥珀"),
 (cite(N, 104, 105, 106), "其它演练区按 Pane 固定", "列表式＝8 个列表演练去掉本项；reserve＝满电重试；escort＝推进舱抢修、无盾重试", "暂停／结果卡"),
 (cite(N, 119), "中间出口只在轻载留空", "列表式五种都留空（其它演练区已列出全部列表演练）", "暂停／结果卡"),
 (cite(N, 20, 24), "双推进式无 ShieldStop 分支；轻载状态行无距离", "escort：FirstShot==ShieldStop →「艉盾截住来弹」（" + cite(H, 756) + "）；patrol 状态行接距接应区", "状态行"),
 (cite(N, 91), "动作列只给 shield／limp", "defend：切换开火许可；incoming：侧推规避", "动作列"),
 (cite(N, 10), "结构键", "加 incoming 的「侧推中」与「对准或来弹」；其余数值仍用 Text_Lambda，不重建", "整树重建条件"),
]: w("| %s |" % " | ".join(r))
w("")
w("## 五、Slate 参数变化\n")
w("没有新区域，全部沿用 HUD393 的状态卡、第一动作列和暂停／结果卡；变化见 `data/slate-params.json`。\n")
w("| 项 | 值 |\n|---|---|")
w("| 状态行（巡逻接应） | 22 pt，宽 436 SU 内；最宽探针（手动飞行，距接应区 3.17 km）不溢出 |")
w("| 读数行（满载自卫） | 两项「余弹 N」「x.xx km　拉开 y m/s」，18 pt，项间 12 SU；最宽探针（3.20 km，拉开 125 m/s）不溢出 |")
w("| 动作列 | 左 516、下 24，192×47，17 pt；满载自卫「切换开火许可」、来弹规避「侧推规避」 |")
w("| 暂停／结果卡 | 列表式 %d 行（暂停 %d、结果 %d 高）；低电量艉盾 %d 行、带盾脱离 %d 行（暂停 287、结果 196 高） |" % (rows_of("full"), 230 + 57 * rows_of("full"), 139 + 57 * rows_of("full"), rows_of("reserve"), rows_of("escort")))
w("")
w("## 六、备用核对（同包）\n")
w("| 项 | 结果 |\n|---|---|")
w("| 七种入口与切换 | 每种演练的暂停／结果卡都能到达旧窗格原有入口；从卡片换到另一种演练后立即按 Esc，暂停的是新演练（%d 次） |" % cnt.get("switchThenEsc", 0))
w("| 暂停／结果出口同位 | 七种演练、暂停与结果，三个出口都在 x 1356／1510／1664、底边 1040 SU（%d 次比对） |" % cnt.get("exitRects", 0))
w("| 取消点击 | 按下后移开再松开，%d 次都没有执行命令 |" % cnt.get("cancel", 0))
w("| 双击、长按 | 双击 %d 次、长按 0.8 s %d 次，各只执行一次，终态与单击相同；按住 Esc 只切换一次；Enter／空格 %d 次未改演练 |" % (cnt.get("dblclick", 0), cnt.get("longPress", 0), cnt.get("enterSpace", 0)))
w("| 失焦 | 四种带动作的演练失焦后都暂停，动作置灰且点击无效（%d 次） |" % cnt.get("focusLoss", 0))
w("| 窄屏 | 16:10、4:3 下卡片按 PatchNarrow387 上移 107 SU，无重叠、无溢出，出口不动（%d 组） |" % cnt.get("narrow", 0))
w("| 减少动态 | 所有 HUD 元素无动画、无过渡；没有新增动效，开关前后终态相同 |")
w("")
w("## 七、代表图\n")
w("都画在 CPU 中性底板上，不是游戏画面，也不含船体；数值来源见下表。\n")
w("| 状态 | 数值来源 | 720 | 1080 |\n|---|---|---|---|")
for sid in SP["images"]:
    st = SP["state"][sid]; src = "开局值" if st["source"] == "t0" else "源码推导，无来源读数留空：" + st.get("why", "")
    w("| %s %s | %s | %s | %s |" % (SP["drills"][st["drill"]]["name"], st["title"], src, shots["720/%s.png" % sid][:12], shots["1080/%s.png" % sid][:12]))
w("\n%s\n" % SP["t0"])
w("## 八、其余状态（只做断言，不出图）\n")
w("| 状态 | 依据 |\n|---|---|")
for g in SP["groups"]:
    for sid in g["states"]:
        if sid in SP["images"]: continue
        st = SP["state"][sid]; w("| %s %s | %s |" % (SP["drills"][st["drill"]]["name"], st["title"], "开局值" if st["source"] == "t0" else st.get("why", "源码推导")))
w("\nN374-01 仍随下一次实际 UI-11 交付。\n")
open(os.path.join(W, "record-variants-p0.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
slate = {"frame": "WayfarerPracticeHUD393.inl, unchanged regions", "newRegions": [],
         "stageLine": {"patrol": "mode + '　距接应区 %.2f km' (22 pt, 436 SU wide)"},
         "readouts": {"defend": ["余弹 %d", "%.2f km　拉开|逼近 %.0f m/s"], "others": "as the template"},
         "actionColumn": {"rect1080": [516, 1009, 192, 47], "defend": {"command": "practice:permit", "caption": "切换开火许可", "primary": "never"},
                          "incoming": {"command": "practice:evade", "caption": "侧推规避", "enabled": "Live && StrafeRemaining<=0", "primary": "enabled && (Held>0 || Fired)"},
                          "reserve": "as shield", "escort": "as limp"},
         "card": {"listRows": rows_of("full"), "reserveRows": rows_of("reserve"), "escortRows": rows_of("escort"), "pauseH": "230 + 57 x rows", "resultH": "139 + 57 x rows",
                  "zone": {d: [z[0] for z in ([z for z in SP["listDrills"] if z[1] != SP["drills"][d]["restart"]] if SP["drills"][d]["kind"] in ("list", "defend", "incoming") else SP["drills"][d]["zone"])] for d in SP["drills"]},
                  "middleExit": {d: ("空 SBox" if not SP["drills"][d]["other"] else "其他演练 practice:light") for d in SP["drills"]}},
         "structureKeyAdds": ["incoming: StrafeRemaining>0", "incoming: Held>0 || Fired"], "resultColor": {"incoming": {"ClearPass": "Good"}}}
json.dump(slate, open(os.path.join(W, "data", "slate-params.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("VP_DOCS lines", len(lines), "citations", len(CITE), "shots", len(shots))
