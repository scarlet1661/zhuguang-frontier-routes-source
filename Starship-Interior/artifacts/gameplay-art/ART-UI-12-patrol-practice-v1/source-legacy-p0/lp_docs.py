# ART-UI-12 legacy panes (Claude): writes the delivery record (record-legacy-p0.md), the Slate parameters (data/slate-params.json) and the
# citation list (data/citations.json) from the spec and the measured data. Every number in the tables comes from shots / checks / occlusion
# / bases json; every file:line is a citation re-found by lp_package.py before freezing.
# Usage: python lp_docs.py <游戏 root> <source dir> <work dir>
import sys, os, json, hashlib
ROOT, SRC, W = sys.argv[1:4]
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SP = J(SRC, "lp_spec.json"); DA = J(W, "data", "legacy-data.json"); BA = J(W, "data", "bases.json"); SH = J(W, "shots", "shots.json")
CK = J(W, "data", "checks.json"); OC = J(W, "data", "occlusion.json")
P = "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/"
H, I, G, U, UH, R, B, K, CH, A = (P + "Private/WayfarerClientHUD.cpp", P + "Private/WayfarerPracticeHUD387.inl", P + "Private/WayfarerGameRuntime.cpp",
    P + "Private/WayfarerPursuit.cpp", P + "Public/WayfarerPursuit.h", P + "Private/WayfarerDriveReadout326.h", P + "Private/WayfarerWorkbench298.inl",
    P + "Private/WayfarerWorkbenchColors.h", P + "Private/WayfarerCharacter.cpp", P + "Private/WayfarerPractice390Audit.inl")
CITE = [  # (file, line, needle) - the record cites only these
 (H, 235, 'OnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event)override{if(Runtime.IsValid()&&Runtime->PursuitPractice.IsSet())'),
 (H, 237, 'Key==EKeys::C?TEXT("travel"):Key==EKeys::X?TEXT("stop"):Key==EKeys::Escape?TEXT("practice:pause")'),
 (H, 238, 'if(!Event.IsRepeat())Command(CmdId)'),
 (H, 735, 'if(P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing)return FString(TEXT("演练已暂停"));'),
 (H, 750, 'if(Engines.Port<1.)return FString(Engines.Balanced?TEXT("左推进受损 · 已配平"):TEXT("左推进受损"));'),
 (H, 752, 'return FString(P.Run.Incoming.Fired?TEXT("来弹"):TEXT("向巡逻区脱离"));'),
 (H, 755, 'case WFPursuit::EResult::MissedGate:return FString(TEXT("错过接应区"));'),
 (H, 756, 'case WFPursuit::EResult::ShieldStop:return FString(TEXT("艉盾截住来弹"));'),
 (H, 772, 'return FString(Part)+(P.Run.Protection.Through>0.?TEXT("被击穿"):TEXT("受击"));'),
 (H, 774, 'case WFPursuit::EResult::ClearPass:return FString(TEXT("已避开来弹"));'),
 (H, 776, 'case WFPursuit::EResult::Patrol:return FString(TEXT("已进入巡逻区"));'),
 (H, 777, 'case WFPursuit::EResult::LostContact:return FString(TEXT("截击艇已放弃搜索"));'),
 (H, 778, 'case WFPursuit::EResult::Intercepted:return FString(TEXT("已被截住"));'),
 (H, 779, 'TEXT("追兵转向"):P.Auto?TEXT("导航规避"):TEXT("手动飞行"),WFPursuit::Separation(P.Run)/1000.,'),
 (H, 780, 'WFPursuit::OpeningRate(P.Run)>=0?TEXT("拉开"):TEXT("逼近")'),
 (H, 786, 'WFDriveReadout::Side(TEXT("左推"),Engines.Port,Engines)'),
 (H, 787, 'P.Run.Hauler.Velocity.Size()'),
 (H, 791, 'FString Line=FString::Printf(TEXT("艉盾 %.0f%%"),100.*S.Charge);'),
 (H, 792, 'if(S.Plate!=WFPursuit::EPlate::None)return Line+FString::Printf(TEXT("　余甲 %.0f%%"),100.*S.PlateIntegrity);'),
 (H, 794, 'P.Run.Incoming.Fired?TEXT("　来弹"):P.Broadside?TEXT("　转舷中"):TEXT("　舰尾迎敌")'),
 (H, 806, 'Line(Body,TEXT("X 手动　C 导航　W/S 加减速　A/D 转向　↑↓ 俯仰"),15);'),
 (H, 823, 'Cmd(Body,TEXT("配平推力"),TEXT("practice:balance")'),
 (H, 824, 'Cmd(Body,TEXT("双机全推"),TEXT("practice:fullthrust")'),
 (H, 825, 'Cmd(Body,TEXT("推进舱抢修"),TEXT("practice:patch"));'),
 (H, 826, 'Cmd(Body,TEXT("无盾重试"),TEXT("practice:limp"));'),
 (H, 827, 'Cmd(Body,TEXT("带盾对照"),TEXT("practice:escort"));'),
 (H, 828, 'Cmd(Body,TEXT("其他演练"),TEXT("practice:light"));'),
 (H, 830, 'Cmd(Body,TEXT("艉盾迎弹"),TEXT("practice:turnaft")'),
 (H, 831, 'Cmd(Body,TEXT("转舷迎弹"),TEXT("practice:turnside")'),
 (H, 832, 'Cmd(Body,TEXT("满电重试"),TEXT("practice:shield"));'),
 (H, 833, 'Cmd(Body,TEXT("低电量重试"),TEXT("practice:reserve"));'),
 (H, 834, 'Cmd(Body,TEXT("其他演练"),TEXT("practice:light"));'),
 (H, 836, 'TPair<FString,FString>(TEXT("轻载"),TEXT("light"))'),
 (H, 841, 'Cmd(Body,TEXT("暂停／继续"),TEXT("practice:pause"));Cmd(Body,TEXT("返回开始界面"),TEXT("practice:back"));'),
 (H, 842, 'Root->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(24,24)[Pane298(Body)];'),
 (I, 6, 'GetCachedGeometry().GetLocalSize().X<1896;}'),
 (I, 37, 'TSharedRef<SWidget> PatchEmpty387(float Width,float Height=47)'),
 (I, 39, 'EBenchControl::Action,17,false);'),
 (I, 45, '.BorderBackgroundColor(Ink298(TEXT("c9caca"))).Padding(FMargin(20,14,20,16))[Body]];'),
 (I, 63, 'if(Damaged&&!D.Balanced)Primary=TEXT("practice:balance");'),
 (I, 72, 'SNew(SBox).HeightOverride(30)[SNew(STextBlock).Text(T(PatchStage387())).Font(Style(22))'),
 (I, 75, 'Readouts->AddSlot().AutoWidth().Padding(0,0,12,0)[SNew(STextBlock).Font(Style(18))'),
 (I, 80, 'Status->AddSlot().AutoHeight().Padding(0,8,0,27)[SNew(SBox).HeightOverride(26)[Readouts]];'),
 (I, 84, 'Views->AddSlot().AutoWidth()[Live?PatchButton387(TEXT("practice:pause"),TEXT("暂停   Esc"),142):PatchEmpty387(142)];'),
 (I, 86, 'Root->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(24,0,0,24)[PatchPanel387(Status,476,168)];'),
 (I, 90, 'SNew(SBox).WidthOverride(Width).HeightOverride(36).VAlign(VAlign_Bottom)'),
 (I, 95, 'D.Balanced?TEXT("恢复双机全推"):TEXT("配平推力"),Live,TEXT(""));'),
 (I, 99, 'Root->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(516,0,0,24)[ActionRow];'),
 (I, 104, 'case EResult::Patrol:Caption=TEXT("已进入接应区");Color=WFBenchColor::Good;break;'),
 (I, 110, 'Page->AddSlot().VAlign(VAlign_Top)[SNew(STextBlock).Text(T(Caption)).Font(Style(26)).ColorAndOpacity(Color)];'),
 (I, 112, 'Padding(0,43,0,0)[SNew(STextBlock).Text(T(TEXT("X 手动   C 导航   W/S 加减速   A/D 转向   ↑↓ 俯仰"))).Font(Style(16))'),
 (I, 113, 'Padding(0,0,0,57)[PatchButton387(TEXT("practice:pause"),TEXT("继续   Esc"),160,true,true)];'),
 (I, 116, 'PatchButton387(TEXT("practice:patch"),TEXT("重新演练"),144,true,!Running)'),
 (I, 117, 'PatchButton387(TEXT("practice:light"),TEXT("其他演练"),144)'),
 (I, 118, 'PatchButton387(TEXT("practice:back"),TEXT("返回开始界面"),192)'),
 (I, 120, 'Padding(0,0,24,PatchNarrow387()?131:24)[PatchPanel387(Page,560,Running?230:139)];'),
 (G, 121, 'void AWayfarerGameRuntime::LoseFocus(){if(PursuitPractice.IsSet()){PursuitPractice->Paused=true;return;}'),
 (G, 122, 'void AWayfarerGameRuntime::TogglePause(){if(PursuitPractice.IsSet()){PursuitPractice->Paused=!PursuitPractice->Paused;return;}'),
 (G, 128, 'if(Command==TEXT("practice:start")){StartPursuitPractice(TEXT("light"));return;}'),
 (G, 130, 'if(Command==TEXT("practice:back")){EndPursuitPractice();return;}'),
 (G, 131, 'if(Command==TEXT("practice:pause")||Command==TEXT("pause")){PursuitPractice->Paused=!PursuitPractice->Paused;return;}'),
 (G, 134, 'if(P.Run.Protection.Equipped&&!P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing){'),
 (G, 135, 'P.Auto=true;P.Broadside=Command==TEXT("practice:turnside");'),
 (G, 149, 'if(P.Run.TwinDrive.IsSet()&&!P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing)'),
 (G, 150, 'P.Run.TwinDrive->Balanced=Command==TEXT("practice:balance");'),
 (G, 159, 'if(Command.StartsWith(TEXT("practice:")))StartPursuitPractice(Command.Mid(9));'),
 (G, 160, 'else if(Command==TEXT("travel"))PursuitPractice->Auto=true;'),
 (G, 161, 'else if(Command==TEXT("stop"))PursuitPractice->Auto=false;'),
 (G, 174, 'if(PursuitPractice.IsSet()){if(!PursuitPractice->Paused)UpdatePursuitPractice(Delta,Manual,Vertical);return;}'),
 (U, 9, 'return {FMath::Lerp(5., 2., Load)*Health, FMath::Lerp(150., 120., Load)*FMath::Lerp(2./3., 1., Health)};'),
 (U, 214, 'double& Engine=Struck->Plate==EPlate::PortDrive?Run.TwinDrive->Port:Run.TwinDrive->Starboard;'),
 (U, 228, 'Run.Incoming.Fired=true;'),
 (U, 275, 'Move(Run.Raider, Correction, {3.,125.}, Field, 7.);'),
 (U, 320, 'Run.Result = EResult::LostContact;'),
 (U, 327, 'if (!Run.Incoming.Enabled && Run.InFiringSolution >= 2.) Run.Result = EResult::Intercepted;'),
 (U, 336, 'Run.Protection.Equipped=Name==TEXT("shield")||Name==TEXT("reserve");'),
 (U, 338, 'if(Name==TEXT("limp")||Name==TEXT("escort")||Name==TEXT("patch")){'),
 (U, 344, 'Run.Incoming.Enabled=Name==TEXT("incoming")||Run.Protection.Equipped||Run.TwinDrive.IsSet();'),
 (UH, 45, 'bool Balanced=false;'),
 (UH, 93, 'bool Auto = true, Paused = false;'),
 (R, 8, 'const double Output=Engines.Balanced?Engines.Available():Capacity;'),
 (R, 10, 'Output<Capacity?TEXT("（配平）"):TEXT(""));'),
 (B, 140, 'SNew(SButton).IsEnabled(Enabled).IsFocusable(Focusable)'),
 (B, 145, 'W->SetOnMouseDoubleClick(FPointerEventHandler::CreateLambda([](const FGeometry&,const FPointerEvent&){return FReply::Handled();}));'),
 (K, 11, 'Text=SRGB(TEXT("e9efed")), Secondary=SRGB(TEXT("a7b6b8"))'),
 (K, 12, 'Good=SRGB(TEXT("5fd3c3")), Loss=SRGB(TEXT("ff8a72"))'),
 (CH, 42, 'Input->BindKey(EKeys::SpaceBar,IE_Pressed,this,&AWayfarerCharacter::JumpIfAllowed);'),
 (CH, 46, 'Input->BindKey(EKeys::C,IE_Pressed,this,&AWayfarerCharacter::Travel);'),
 (CH, 50, 'Input->BindKey(EKeys::X,IE_Pressed,this,&AWayfarerCharacter::StopFlight);'),
 (CH, 56, 'Input->BindKey(EKeys::Escape,IE_Pressed,this,&AWayfarerCharacter::ToggleMenu);'),
 (CH, 144, 'if(Runtime){Runtime->TogglePause();return;}'),
 (A, 30, 'if(Step==6)Ok&=Hud->AuditPracticeKey387(false);else FCoreDelegates::ApplicationWillDeactivateDelegate.Broadcast();'),
 (A, 38, 'case 12:Ok=Click(TEXT("practice:limp"));break;'),
 (A, 39, 'case 13:Ok=Pointer(TEXT("practice:pause"))&&R.PursuitPractice->Paused;break;'),
 (A, 41, 'case 17:Ok=Click(TEXT("title:practice:start"));break;'),
 (A, 42, 'case 18:Ok=Pointer(TEXT("practice:pause"))&&R.PursuitPractice->Paused;break;'),
]
c = lambda f, l: "%s:%d" % (f.split("/")[-1], l)
def cite(f, *ls):
    for l in ls: assert any(x[0] == f and x[1] == l for x in CITE), ("uncited", f, l)
    return f.split("/")[-1] + ":" + "、".join(str(l) for l in ls)
json.dump([{"file": f, "line": l, "needle": n} for f, l, n in CITE], open(os.path.join(W, "data", "citations.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

# ---------- Slate parameters (1080 SU; 720 = x0.666 with the same anchors) ----------
L = SP["L"]; rect = lambda key, pred: next(([r["x0"], r["y0"], round(r["x1"] - r["x0"], 1), round(r["y1"] - r["y0"], 1)] for r in SH["rects"][key] if pred(r)), None)
cards = {}
for d in ("light", "shield", "limp"):
    rows = -(-len(SP["drills"][d]["zone"]) // 3)
    cards[d] = {"zoneRows": rows, "pauseH": 230 + 57 * rows, "resultH": 139 + 57 * rows,
                "pauseCard": rect("1080/%s-paused" % d, lambda r: r["cls"] == "plate" and r["x0"] > 1000), "resultCard": rect("1080/%s-result" % d, lambda r: r["cls"] == "plate" and r["x0"] > 1000),
                "zone": [[z[0], z[1], rect("1080/%s-result" % d, lambda r, z=z: r["cls"].startswith("btn") and r["cmd"] == z[1] and r["text"] == z[0])] for z in SP["drills"][d]["zone"]],
                "resume": rect("1080/%s-paused" % d, lambda r: r["cmd"] == "practice:pause" and r["x0"] > 1000)}
slate = {"units": SP["units"], "button": "PatchButton387 = BenchButton(Id, Caption, Click, Enabled, Selected=false, Primary, Explain=false, EBenchControl::Action, 17, Focusable=false) " + cite(I, 39) + "; empty slot = PatchEmpty387 " + cite(I, 37),
         "panel": "PatchPanel387: SBorder panel_solid, BorderBackgroundColor Ink298(c9caca), Padding(20,14,20,16) " + cite(I, 45),
         "statusCard": {"anchor": "HAlign_Left VAlign_Bottom Padding(24,0,0,24)", "size": [476, 168], "rect1080": rect("1080/limp-running", lambda r: r["cls"] == "plate"),
                        "stage": {"box": "SBox H30", "pt": 22, "rect1080": [44, 902, 436, 30]}, "readouts": {"box": "SBox H26, slot Padding(0,8,0,27)", "pt": 18, "itemGap": 12},
                        "row": {"y1080": 993, "slots": [["空 SBox", 44, 139], ["空 SBox", 191, 139], ["暂停   Esc（Live）／PatchEmpty387(142)", 338, 142]], "h": 47}},
         "actionColumn": {"anchor": "HAlign_Left VAlign_Bottom Padding(516,0,0,24)", "column": [516, 1009, 192, 47], "reasonBox": "SBox 192x36 VAlign_Bottom + 8, 空", "only": "shield / limp 各一个切换；light 不建这一行"},
         "card": {"anchor": "HAlign_Right VAlign_Bottom Padding(0,0,24, narrow?131:24)", "narrow": "Root 宽 < 1896 SU（PatchNarrow387）", "w": 560,
                  "caption": {"pt": 26, "dy": 0}, "keys": {"pt": 16, "dy": 43, "color": "Secondary"}, "resume": {"w": 160, "primary": True, "above": "最上一行其它演练（无则出口）57 SU"},
                  "zone": "每行 3 格，落在出口三列（144／144／192，间距 10），自出口向上每行 57 SU", "exits": [[1356, 993, 144, 47], [1510, 993, 144, 47], [1664, 993, 192, 47]],
                  "heights": "暂停 230 + 57×行数；结果 139 + 57×行数", "perDrill": cards},
         "colors": {"Text": "#e9efed", "Secondary": "#a7b6b8", "Disabled": "#56686c", "Amber": "#ffb547", "OnAmber": "#231705", "Good": "#5fd3c3", "Loss": "#ff8a72", "source": cite(K, 11, 12)},
         "structureKey": ["Profile", "Paused && Result==Pursuing", "Result!=Pursuing", "shield: Broadside（切换按钮命令）", "limp: Balanced（切换按钮命令）", "limp: Port<1 && !Balanced && Live（琥珀）", "PatchNarrow387()"],
         "lambdas": ["状态行（Auto、Fired、Broadside、Port<1）", "读数（km、拉开／逼近、艉盾%、余甲%、左右推、m/s）"]}
json.dump(slate, open(os.path.join(W, "data", "slate-params.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

# ---------- record ----------
bases = {(b["id"], b["tier"]): b for b in BA["bases"]}
shots = {s: sha(os.path.join(W, "shots", s)) for s in SH["shots"]}
def shotname(tier, sid): return next(s for s in SH["shots"] if s.startswith(tier + "/" + sid))
def v(sid):  # what the candidate draws, read back from the 1080 geometry
    rs = SH["rects"]["1080/" + sid]; t = [r["text"] for r in rs if r["cls"] == "t" and r["text"]]
    btn = [(r["text"], r["style"]) for r in rs if r["cls"].startswith("btn")]
    return t, btn
oc = OC["states"]; ck = CK
lines = []; w = lines.append
w("# ART-UI-12 三种旧演练紧凑界面候选（MAIN390／391）\n")
w("CPU 设计候选：只做表现方案，没有接 Unreal、没有运行客户端，`installed`／`unrealVerified`／`gpuVerified` 均为 false。清单 5 · NEED-05。接口按 `Docs/ArtContracts/ART-UI-12-legacy-panes-main391.json`；原图唯一入口 `Review390/originals-for-claude.json`（%s），逐路径和 SHA 引用，复制 0 张。现装抢修演练只作对照，不重做。\n" % BA["indexSha256"][:8])
w("## 一、结论\n")
w("- **进行中**：只留现装抢修演练同一块状态卡（左下 476×168 SU）：状态行、读数、「暂停   Esc」。艉盾和带伤脱离各有一个切换动作，放在抢修演练的第一动作列（516 SU）。轻载没有作业动作，不为填槽加按钮。")
w("- **暂停与结果**：集中在右下 560 宽卡片。「重新演练／其他演练／返回开始界面」三个出口和现装抢修演练同位；出口上方是「其它演练区」，旧窗格能到的入口全部保留：轻载 7 个演练，艉盾「低电量重试」，带伤脱离「推进舱抢修」「带盾对照」。")
w("- **结果优先**：`Result≠Pursuing` 时一律显示结果卡；`Paused=true` 也不出暂停页（艉盾、带伤脱离两张结果原图本身就是暂停中拍的）。暂停时切换动作置灰，结果时不画。")
run_share = sorted({oc[k]["candidateSharePct"] for k in oc if k.endswith("-running")}); old_share = sorted({oc[k]["oldPaneSharePct"] for k in oc})
w("- **占屏**：进行中 HUD %.1f–%.1f%%（旧窗格 %.1f–%.1f%%）。候选遮住的船体像素：艉盾、带伤脱离 0；轻载起始机位船首下缘 %d px@720（%.1f%%），落在状态卡上沿。" % (
    run_share[0], run_share[-1], old_share[0], old_share[-1], oc["720/light-running"]["shipPixelsUnderCandidate"], 100 * oc["720/light-running"]["shipPixelsUnderCandidate"] / oc["720/light-running"]["shipPixelsTotal"]))
w("- **检查**：样板 %d 项交互与布局检查，失败 %d（守卫、琥珀、重叠、溢出、720 字号下限、结果优先、双击、按住 Esc、失焦、出口同位、窄屏、分辨率切换、全部入口可达）。\n" % (ck["checks"], len(ck["failures"])))
w("## 二、三种演练的三态\n")
w("文字为候选在 1080p 实际画出的内容（`shots/shots.json`）；括号内为按钮状态，琥珀＝主按钮，灰＝不可用。\n")
w("| 演练 | 进行中 | 暂停 | 结束 |\n|---|---|---|---|")
for d in ("light", "shield", "limp"):
    cells = []
    for s in ("running", "paused", "result"):
        t, btn = v("%s-%s" % (d, s)); stl = {"confirm": "琥珀", "off": "灰", "action": ""}
        cells.append("<br>".join(["文字：" + "／".join(t)] + ["按钮：" + "、".join(b + ("（%s）" % stl[st] if stl[st] else "") for b, st in btn)]))
    w("| %s | %s |" % (SP["drills"][d]["name"], " | ".join(cells)))
w("")
w("## 三、命令／字段／守卫／出处\n")
w("现装源码与 MAIN391 契约快照一致（SHA 见 `inputs.json`）。「原图记录」为 Review390 phase-114 中该图旧窗格的文字。\n")
w("| 演练 | 元素 | 字段或命令 | 显示／可用条件（沿现装守卫） | 现装出处 |\n|---|---|---|---|---|")
rows3 = [
 ("共用", "状态卡「暂停   Esc」", "`practice:pause`", "仅进行中（Pursuing 且未暂停）；暂停、结束时该位为空 SBox", cite(I, 84) + "；命令 " + cite(G, 131)),
 ("共用", "暂停卡「继续   Esc」（琥珀）", "`practice:pause`", "Pursuing 且 Paused", cite(I, 113)),
 ("共用", "暂停卡标题、按键行", "—", "同现装抢修演练；旧窗格常驻的按键行只在暂停卡", cite(I, 110, 112) + "；旧 " + cite(H, 806)),
 ("共用", "「重新演练」", "`practice:light`／`practice:shield`／`practice:limp`", "暂停、结束；结束时琥珀", cite(I, 116) + "；命令 " + cite(G, 159)),
 ("共用", "「其他演练」", "`practice:light`", "暂停、结束（艉盾、带伤脱离）", cite(I, 117) + "；旧 " + cite(H, 828, 834)),
 ("共用", "「返回开始界面」", "`practice:back`", "暂停、结束", cite(I, 118) + "；命令 " + cite(G, 130)),
 ("共用", "结果优先", "`Run.Result`、`Paused`", "Result≠Pursuing 显示结果卡；暂停文字只在 Pursuing", "旧 " + cite(H, 735)),
 ("轻载", "状态行「导航规避／手动飞行」", "`P.Auto`", "进行中、暂停；「追兵转向」需背炮，轻载到不了", cite(H, 779)),
 ("轻载", "读数「2.40 km」「拉开 0 m/s」", "`Separation`、`OpeningRate`", "有值即显示（暂停、结束沿用冻结值）", cite(H, 779, 780)),
 ("轻载", "其它演练区 7 项", "`practice:full／defend／incoming／shield／limp／damaged／patrol`", "暂停、结束；中间出口位空 SBox（其他演练对轻载就是这一区）", "旧 " + cite(H, 836)),
 ("轻载", "结果「截击艇已放弃搜索」（Good）／「已被截住」（Loss）", "`EResult::LostContact／Intercepted`", "结束", cite(H, 777, 778)),
 ("艉盾", "状态行「舰尾迎敌／转舷中／来弹」", "`P.Broadside`、`Incoming.Fired`", "进行中、暂停；来弹用 Loss 色", cite(H, 794)),
 ("艉盾", "读数「艉盾 100%」「余甲 x%」", "`Protection.Charge`、`PlateIntegrity`（Plate≠None 时）", "有值即显示", cite(H, 791, 792)),
 ("艉盾", "切换「转舷迎弹」↔「艉盾迎弹」", "`practice:turnside`／`practice:turnaft`", "Equipped && !Paused && Pursuing；暂停灰、结束不画；显示的是可切换到的另一姿态", cite(G, 134, 135) + "；旧 " + cite(H, 830, 831)),
 ("艉盾", "其它演练区「低电量重试」", "`practice:reserve`", "暂停、结束；reserve 本轮仍走原窗格", "旧 " + cite(H, 833)),
 ("艉盾", "结果「艉盾截住来弹」（Good）、部位＋受击／被击穿（Loss）、「已避开来弹」", "`EResult::ShieldStop／HullHit／ClearPass`", "结束", cite(H, 756, 772, 774)),
 ("带伤脱离", "状态行「左推进受损」（Loss）／「来弹」／「向接应区脱离」", "`Port<1`、`Incoming.Fired`、`FirstShot`", "左推进受损在进行中和结束都显示；来弹只在首发未定时", cite(H, 750, 752)),
 ("带伤脱离", "读数「左推 39%（Loss）」「右推 100%」「105 m/s」", "`WFDriveReadout::Side`、`Run.Hauler.Velocity.Size()`（MAIN392 勘误路径）", "配平后弱侧显示「（配平）」", cite(H, 786, 787) + "；" + cite(R, 8, 10)),
 ("带伤脱离", "切换「配平推力」↔「恢复双机全推」", "`practice:balance`／`practice:fullthrust`", "TwinDrive && !Paused && Pursuing；左推受损且未配平时琥珀（同抢修演练）", cite(G, 149, 150) + "；" + cite(I, 63, 95)),
 ("带伤脱离", "其它演练区「推进舱抢修」「带盾对照」", "`practice:patch`、`practice:escort`", "暂停、结束；escort 本轮仍走原窗格", "旧 " + cite(H, 825, 827)),
 ("带伤脱离", "结果「已进入接应区」（Good）／「错过接应区」（Loss）／「已被截住」（Loss）", "`EResult::Patrol／MissedGate／Intercepted`", "结束", cite(H, 755, 776, 778) + "；" + cite(I, 104)),
]
for r in rows3: w("| %s |" % " | ".join(r))
w("\n结果颜色按本演练目标：达成为 Good，受损、被截、错过为 Loss，其余为正文色（现装抢修演练同此规则）。\n")
w("## 四、Slate 区域与字号\n")
w("完整参数见 `data/slate-params.json`（1080p SU；720p 为 ×0.666，锚点不变）。\n")
w("| 区域 | 锚点与尺寸（SU） | 字号 | 说明 |\n|---|---|---|---|")
w("| 状态卡 | 左 24、下 24，476×168，Padding(20,14,20,16) | 状态行 22 pt（SBox H30）、读数 18 pt（SBox H26，项间 12） | 与 %s 相同 |" % cite(I, 86))
w("| 状态卡按钮行 | y 993，三格 139／139／142，间距 8，H47 | 17 pt | 前两格空 SBox；第三格「暂停   Esc」仅进行中 |")
w("| 动作列 | 左 516、下 24，192×47；上方原因框 192×36 空 | 17 pt | 只有艉盾、带伤脱离；%s |" % cite(I, 99))
for d in ("light", "shield", "limp"):
    cc = cards[d]; w("| %s 暂停／结果卡 | 右 24、下 24（窄屏下 131），560 宽；暂停 %d、结果 %d 高 | 标题 26 pt、按键行 16 pt、按钮 17 pt | 其它演练区 %d 行，每行 3 格对齐出口列 |" % (SP["drills"][d]["name"], cc["pauseH"], cc["resultH"], cc["zoneRows"]))
w("| 出口 | x 1356／1510／1664，宽 144／144／192，y 993 | 17 pt | 与 %s 同位 |" % cite(I, 116, 117, 118))
w("\n按钮一律用 PatchButton387（BenchButton，Focusable=false，%s）；空槽用 PatchEmpty387。结构键只含 Profile、暂停／结果、切换按钮命令、带伤脱离琥珀与否、窄屏；状态行文字和读数用 Text_Lambda 刷新，不整树重建。\n" % cite(B, 140, 145))
w("## 五、原图与玩家图\n")
w("样板 `legacy.html` 可切三演练、三状态、720p／1080p 和 16:9／16:10／4:3（后两种只作布局检查），另有「窗口失去焦点」和「对照：现装抢修演练原图」两个开关，Esc／C／X 可用键盘。对照开关原样显示 Review390 hud-depart／hud-paused／hud-missed，不叠任何候选元素。玩家图共 %d 张，每态每档一张，不带标注。\n" % len(SH["shots"]))
w("底图按原路径引用：页面在旧窗格矩形上画一块背景色（取窗格外一圈中位色），不改原图像素，不复制。旧窗格下的船体像素在原图中不存在，未补画：轻载四张同版原图机位相同，船体左上角都在旧窗格下；艉盾船尾左端贴着旧窗格。\n")
w("| 状态 | 底图（Review390） | 原图记录 | 推导／留空 | 玩家图 720／1080 |\n|---|---|---|---|---|")
for g in SP["groups"]:
    for sid in g["states"]:
        st = SP["state"][sid]; b7 = bases[(st["base"], "720")]; b1 = bases[(st["base"], "1080")]
        rec = "；".join("%s：%s" % (k, "／".join(x)) for k, x in st["record"].items()) or "无（源码推导）"
        der = "；".join("%s：%s" % (k, x) for k, x in st["derived"].items()) or "—"
        s7, s1 = shotname("720", sid), shotname("1080", sid)
        w("| %s %s | %s.png（720 %s／1080 %s） | %s | %s | `shots/%s` %s／`shots/%s` %s |" % (g["title"], st["title"], st["base"], b7["sha256"][:8], b1["sha256"][:8], rec, der, s7, shots[s7][:8], s1, shots[s1][:8]))
w("\n轻载结果的推导依据：%s 中轻载上限 150 m/s、加速 5 m/s²，截击艇上限 125 m/s（%s）；轻载没有接应区也不开火（%s），自动导航下间距只增不减，射界拦截条件（%s）不会成立，以失去跟踪后搜索结束（%s）。\n" % (
    cite(U, 9), cite(U, 275), cite(U, 344), cite(U, 327), cite(U, 320)))
w("## 六、备用：窄屏、减少动态、键盘与取消点击\n")
w("### 6.1 窄屏\n")
w("沿用现装 PatchNarrow387（%s）：画布宽度低于 1896 SU 时，暂停／结果卡整体上移 107 SU。三种演练的动作列最多到 708 SU，4:3 下卡片从 856 SU 起，本来不会相撞；仍按现装规则上移，保证同一宽度下四种演练的出口位置一致。\n" % cite(I, 6, 120))
nar = ck["counts"].get("narrow", 0)
w("| 画布 | 卡片 | 检查 |\n|---|---|---|")
w("| 16:9（1920 SU） | 下 24 | 18 张玩家图，0 重叠、0 溢出 |")
w("| 16:10（1728 SU） | 下 131 | 720／1080 各 9 态＋失焦：0 重叠、0 溢出，出口在暂停与结果间不动 |")
w("| 4:3（1440 SU） | 下 131 | 同上（窄屏检查共 %d 组） |\n" % nar)
w("### 6.2 减少动态\n")
w("候选没有新增动效，也没有用 CSS 动画或延时模拟输入保护；开、关减少动态时终态相同。现装 DrillStage／DrillReady 只绑在抢修演练上；工程若给旧演练状态行复用 DrillStage，减少动态下应直接显示终态，与 MAIN388 相同。轻载暂停底图 light-paused 本身就是在减少动态开启时拍的。\n")
w("### 6.3 键盘与取消点击预期\n")
w("| 输入 | 进行中 | 暂停 | 结束 | 出处 |\n|---|---|---|---|---|")
for r in [
 ("Esc（视口或 HUD 有焦点）", "暂停", "继续", "切换 Paused，画面仍是结果卡", cite(H, 235, 237, 238) + "、" + cite(CH, 56, 144) + "、" + cite(G, 122)),
 ("按住 Esc", "只切换一次，自动重复忽略", "同左", "同左", cite(H, 238)),
 ("窗口失焦", "暂停", "保持暂停", "Paused=true，结果卡不变", cite(G, 121)),
 ("C／X", "导航规避／手动飞行", "仍改 Auto（现装无暂停守卫），状态行跟着变", "改 Auto，结果卡不变", cite(G, 160, 161)),
 ("Enter／空格", "不按任何演练按钮；空格为上升", "同左", "同左", cite(B, 140) + "、" + cite(CH, 42)),
 ("按下→移出→松开", "不执行；不取键盘焦点", "同左", "同左", cite(B, 140)),
 ("完整单击", "执行一次，焦点回视口", "同左", "同左", cite(I, 39)),
 ("双击", "第二下被吞，只执行一次", "同左", "同左", cite(B, 145)),
 ("Tab／方向键", "演练按钮都不可取焦点，候选不新增可抢焦点的控件", "同左", "同左", cite(I, 39)),
]: w("| %s |" % " | ".join(r))
w("\n样板实测：双击 %d 次，落点 %s，全部只执行一次；Enter／空格 %d 次未改演练；按住 Esc %d 次各切换一次；失焦 %d 次后切换动作置灰且点不动。\n" % (
    ck["counts"]["dblclick"], "、".join("%s %d" % ({"empty": "空白处", "left": "已离开本演练", "same": "同一按钮"}[k.split(":")[1]], n) for k, n in ck["counts"].items() if k.startswith("landing:")),
    ck["counts"]["enterSpace"], ck["counts"]["heldEsc"], ck["counts"]["focusLoss"]))
w("## 七、缺口与差异\n")
for t in [
 "轻载结果没有同版实拍，按源码推导；结束读数无来源，玩家图留空，文件名带 `-derived`。",
 "轻载暂停的间距和拉开速度没有记录（旧窗格暂停时该行改显「演练已暂停」），留空；带伤脱离暂停的状态行同理，按起始航速推导为「向接应区脱离」。",
 "从开始界面「追逐演练」或「其他演练」进入的都是轻载进行中（%s；%s），候选运行态不再列演练，换演练要先按 Esc 或等结果。工程审计需改走暂停入口（契约 testAdaptation 已注明）。" % (cite(G, 128), cite(UH, 93)),
 "文案与现装抢修演练统一：「向巡逻区脱离」→「向接应区脱离」，「已进入巡逻区」→「已进入接应区」，「左推进受损 · 已配平」→「左推进受损」（配平只在读数「（配平）」出现）；「满电重试」「无盾重试」作为重开时统一为「重新演练」。",
 "「来弹」只在首发未定时显示：现装 Fired 不复位（%s），带伤脱离首发落空或未伤推进时旧窗格会一直显示「来弹」（%s）。" % (cite(U, 228), cite(H, 752)),
 "演练标题「追逐演练　X」与常驻按键行不再显示（同现装抢修演练）。reserve、escort 及满载、来弹、推进受损、巡逻、自卫仍走原窗格（契约 otherProfileRule）。",
 "相机不在本候选范围：旧演练沿用旧机位，轻载起始画面船首下缘约 %d px@720 落入状态卡上沿。" % oc["720/light-running"]["shipPixelsUnderCandidate"],
]: w("- " + t)
w("")
open(os.path.join(W, "record-legacy-p0.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("LP_DOCS lines", len(lines), "citations", len(CITE), "shots", len(shots))
