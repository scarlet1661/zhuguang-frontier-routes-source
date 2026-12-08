# ART-UI-12 MAIN388 (Claude): read-only check of the continuous path 开始界面 → 追逐演练 → 带伤脱离 → 推进舱抢修 → 暂停 → 重新演练 →
# 返回开始界面 (and 其他演练 → 返回开始界面) on the installed MAIN387 client, plus the backup reduced-motion / keyboard end-state table.
# Every cited line is re-read here: the script fails if a cited file no longer has the expected code at that line (Codex is editing some
# of these files for MAIN388), and it records each file's SHA-256. Evidence frames are the Review387 originals by path + SHA (not copied).
# Usage: python u12r_flow388.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
PRJ = os.path.join(ROOT, "Starship-Unreal-Lab", "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private")
ENG = r"C:\Program Files\Epic Games\UE_5.8\Engine\Source\Runtime\Slate\Private"
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review387"); IDX = os.path.join(EV, "originals-for-claude.json")
REFS = {   # id: (root, relative file, line, expected text on that line)
    "benchFocusable": ("prj", "WayfarerWorkbench298.inl", 140, "IsFocusable(true)"),
    "benchDoubleClick": ("prj", "WayfarerWorkbench298.inl", 145, "SetOnMouseDoubleClick"),
    "patchClickFocus": ("prj", "WayfarerPracticeHUD387.inl", 39, "Command(Id);if(FSlateApplication::IsInitialized())FSlateApplication::Get().SetAllUserFocusToGameViewport();"),
    "practicePreviewKeys": ("prj", "WayfarerClientHUD.cpp", 234, 'Key==EKeys::Escape?TEXT("practice:pause"):nullptr;'),
    "practicePreviewRest": ("prj", "WayfarerClientHUD.cpp", 236, "            return FReply::Unhandled();"),
    "titleFocusTick": ("prj", "WayfarerClientHUD.cpp", 252, "if(TitlePendingFocus)FocusTitle();"),
    "commandRebuild": ("prj", "WayfarerClientHUD.cpp", 495, "Runtime->Execute(Id);"),
    "titleFocusTarget": ("prj", "WayfarerTitle316.inl", 13, "SetUserFocus(0,TitleButtons[TitleIndex],EFocusCause::Navigation);"),
    "titleFocusPending": ("prj", "WayfarerTitle316.inl", 90, "TitlePendingFocus=true;"),
    "titleKeys": ("prj", "WayfarerTitle316.inl", 34, "K==EKeys::Tab"),
    "practicePauseToggle": ("prj", "WayfarerGameRuntime.cpp", 122, "if(PursuitPractice.IsSet()){PursuitPractice->Paused=!PursuitPractice->Paused;return;}"),
    "practiceSpaceVertical": ("prj", "WayfarerGameRuntime.cpp", 238, "PursuitPractice.IsSet()"),
    "escBinding": ("prj", "WayfarerCharacter.cpp", 56, "EKeys::Escape,IE_Pressed,this,&AWayfarerCharacter::ToggleMenu"),
    "enterBinding": ("prj", "WayfarerCharacter.cpp", 47, "EKeys::Enter"),
    "tabBinding": ("prj", "WayfarerCharacter.cpp", 51, "EKeys::Tab,IE_Pressed,this,&AWayfarerCharacter::Details"),
    "benchBlockedWhilePaused": ("prj", "WayfarerWorkbench298.inl", 123, "return !G.Blocked()&&G.Panel.IsEmpty()&&(G.Seated||G.External);"),
    "drillReducedShared": ("prj", "WayfarerPracticeMotion388.inl", 32, "DrillMotion->Reduced=Motion->Reduced;"),
    "drillStopLifecycle": ("prj", "WayfarerPracticeMotion388.inl", 21, "if(P.Paused||P.Run.Result!=WFPursuit::EResult::Pursuing||"),
    "feedbackHitInvisible": ("prj", "WayfarerWorkbenchMotion.h", 105, "Visibility(EVisibility::SelfHitTestInvisible)"),
    "auditMenus": ("prj", "WayfarerPractice387Audit.inl", 14, 'Click(TEXT("title:practice:start"))||!Click(TEXT("practice:limp"))||!Click(TEXT("practice:patch"))'),
    "auditExits": ("prj", "WayfarerPractice387Audit.inl", 25, 'Click(TEXT("practice:light"))'),
    "auditEsc": ("prj", "WayfarerPractice387Audit.inl", 48, "AuditPracticeKey387(true)&&P.Paused"),
    "auditRestart": ("prj", "WayfarerPractice387Audit.inl", 57, 'Click(TEXT("practice:patch"))'),
    "slateMouseDownFocus": ("eng", r"Framework\Application\SlateApplication.cpp", 5485, "set it to the leaf-most widget under the mouse"),
    "slateMouseDownFocusCall": ("eng", r"Framework\Application\SlateApplication.cpp", 5502, "SetUserFocus(PointerEvent.GetUserIndex(), NewFocusedWidgetPath, EFocusCause::Mouse);"),
    "buttonFocusable": ("eng", r"Widgets\Input\SButton.cpp", 274, "return bIsFocusable;"),
    "buttonAcceptDown": ("eng", r"Widgets\Input\SButton.cpp", 296, "EUINavigationAction::Accept"),
    "buttonAcceptUpClick": ("eng", r"Widgets\Input\SButton.cpp", 336, "Reply = ExecuteOnClick();"),
    "buttonReleaseOutside": ("eng", r"Widgets\Input\SButton.cpp", 424, "bool bEventOverButton = IsHovered();"),
    "acceptEnter": ("eng", r"Framework\Application\NavigationConfig.cpp", 32, "EKeys::Enter, EUINavigationAction::Accept"),
    "acceptSpace": ("eng", r"Framework\Application\NavigationConfig.cpp", 33, "EKeys::SpaceBar, EUINavigationAction::Accept"),
    "userFocusPath": ("engpub", r"Framework\Application\SlateUser.h", 140, "StrongFocusPath = WeakFocusPath.ToWidgetPathRef();"),
    "focusPathTruncate": ("core", r"Layout\WidgetPath.h", 240, "ToWidgetPathRef( EInterruptedPathHandling::Type InterruptedPathHandling = EInterruptedPathHandling::Truncate"),
}
ROOTS = {"prj": PRJ, "eng": ENG, "engpub": r"C:\Program Files\Epic Games\UE_5.8\Engine\Source\Runtime\Slate\Public", "core": r"C:\Program Files\Epic Games\UE_5.8\Engine\Source\Runtime\SlateCore\Public"}
PREFIX = {"eng": "UE_5.8/Engine/Source/Runtime/Slate/Private/", "engpub": "UE_5.8/Engine/Source/Runtime/Slate/Public/", "core": "UE_5.8/Engine/Source/Runtime/SlateCore/Public/"}
files, refs = {}, {}
for k, (root, rel, line, text) in REFS.items():
    p = os.path.join(ROOTS[root], rel); lines = open(p, encoding="utf-8-sig", errors="replace").read().splitlines()
    near = [n for n in sorted(range(max(1, line - 40), min(len(lines), line + 40) + 1), key=lambda n: abs(n - line)) if text in lines[n - 1]]
    assert near, ("cited code not found near the hint line", k, rel, line); line = near[0]      # Codex edits shift lines; record where it is now
    name = rel.replace("\\", "/") if root == "prj" else PREFIX[root] + rel.replace("\\", "/")
    files.setdefault(name, sha(p)); refs[k] = "%s:%d" % (name.split("/")[-1], line)
raw = open(os.path.join(EV, "cpu.json"), "rb").read(); CPU = json.loads(raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig"))
installed = {}
for name, now in files.items():
    if name.startswith("UE_5.8/"): continue
    inst = CPU["sourceHashes"].get("WayfarerRuntime/Private/" + name)
    installed[name] = {"main387Installed": inst, "now": now, "same": inst == now}
BK = os.path.join(EV, "backup", "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private", "WayfarerWorkbench298.inl")
cur = open(os.path.join(PRJ, "WayfarerWorkbench298.inl"), encoding="utf-8-sig").read().splitlines(); old = open(BK, encoding="utf-8-sig").read().splitlines()
bench = [int(refs[k].split(":")[1]) for k in ("benchFocusable", "benchDoubleClick")]
installed["WayfarerWorkbench298.inl"]["citedLinesSameInPreMain387BackupAndNow"] = all(cur[n - 1] == old[n - 1] for n in bench)
assert installed["WayfarerWorkbench298.inl"]["citedLinesSameInPreMain387BackupAndNow"], "BenchButton lines differ from the pre-MAIN387 backup"
INDEX = json.load(open(IDX, encoding="utf-8")); assert sha(IDX).startswith("68756dc2")
frame = lambda tier, v: next({"path": os.path.relpath(i["path"], ROOT).replace("\\", "/"), "sha256": i["sha256"]} for i in INDEX["images"]
                             if i["height"] == int(tier) and i["view"] == "hud-%s.png" % v)
for i in INDEX["images"]: assert sha(i["path"]) == i["sha256"], i["path"]
path = [
    {"step": "开始界面 → 追逐演练 → 带伤脱离 → 推进舱抢修", "evidence": [refs["auditMenus"], refs["userFocusPath"], refs["focusPathTruncate"], refs["practicePreviewKeys"]],
     "frames": ["depart"],
     "focus": "点过的标题与选择按钮随重建消失，焦点路径截到仍在的 HUD 根（默认截断）；进入抢修演练后 Esc/C/X 由演练处理，其余键冒泡到游戏视口",
     "result": "无问题"},
    {"step": "演练中点击动作（配平、派工、接手、领件、旁路、切视角）", "evidence": [refs["patchClickFocus"], refs["benchDoubleClick"]],
     "frames": ["damaged", "balanced", "enroute", "permission", "console", "taken", "isolating", "isolated", "bypass", "limited"],
     "focus": "完整点击后焦点交回游戏视口；双击的第二下被吞掉，不落到原位替换的按钮", "result": "无问题；取消的点击见 F388-01"},
    {"step": "暂停（Esc、暂停按钮或窗口失焦）", "evidence": [refs["escBinding"], refs["practicePauseToggle"], refs["practicePreviewKeys"], refs["auditEsc"]],
     "frames": ["paused"], "focus": "暂停卡首帧可点；视口有焦点时 Esc 经角色按键绑定切换演练暂停，HUD 有焦点时由演练预览处理，两条路只触发一次；连发忽略",
     "result": "无问题"},
    {"step": "重新演练（暂停卡或结果卡）", "evidence": [refs["auditRestart"], refs["commandRebuild"]], "frames": ["depart", "missed"],
     "focus": "新一轮回到出发状态，焦点交回游戏视口；MAIN388 播放器按 practice:patch 复位，不补播", "result": "无问题"},
    {"step": "结果（已进入／错过接应区）", "evidence": [refs["drillStopLifecycle"]], "frames": ["arrived", "locker", "missed"],
     "focus": "结果卡首帧可点，三个出口与暂停卡同位；Esc 无可见变化", "result": "无问题"},
    {"step": "返回开始界面（暂停卡、结果卡，或 其他演练 → 演练窗格 → 返回开始界面）", "evidence": [refs["auditExits"], refs["titleFocusPending"], refs["titleFocusTick"], refs["titleFocusTarget"]],
     "frames": ["return"], "focus": "点击回调先把焦点交给视口，下一帧标题把焦点放回原菜单项（原图焦点框在「继续航程」；用键盘进入的玩家回到「追逐演练」）；会话与存档不变（Codex 已验）",
     "result": "无问题"},
]
finding = {
    "id": "F388-01", "kind": "焦点", "title": "取消的点击会把键盘焦点留在演练按钮上，之后 Enter／空格会按下它",
    "client": INDEX["executableSHA"],
    "repro": ["受击未配平时，在「配平推力」上按下鼠标左键", "指针移出按钮后松开（不构成点击）", "按 Enter 或空格", "结果：执行配平推力；任一演练按钮同理，例如空格会按下「恢复双机全推」而解除配平"],
    "why": [
        "BenchButton 是可聚焦按钮（%s）；Slate 按下鼠标时把键盘焦点交给指针下最深的可聚焦控件（%s、%s；按钮可聚焦取 bIsFocusable，%s）" % (refs["benchFocusable"], refs["slateMouseDownFocus"], refs["slateMouseDownFocusCall"], refs["buttonFocusable"]),
        "在按钮外松手不触发点击（%s），所以 PatchButton387 点击回调里交回视口的那一句不执行（%s）" % (refs["buttonReleaseOutside"], refs["patchClickFocus"]),
        "演练预览只拦 C、X、Esc，其余键原样放行（%s、%s）；Enter 与空格是按钮的“确认”键（%s、%s），按下即点击（%s、%s）" % (refs["practicePreviewKeys"], refs["practicePreviewRest"], refs["acceptEnter"], refs["acceptSpace"], refs["buttonAcceptDown"], refs["buttonAcceptUpClick"]),
        "空格在演练里本是上升键（%s），焦点留在按钮上时会被按钮吃掉；焦点要到下一次完整点击或该按钮随状态重建才离开" % refs["practiceSpaceVertical"],
    ],
    "expected": "演练按钮只响应鼠标；Enter／空格不执行演练命令，空格仍是上升；Esc 仍只切换暂停（与 P0、staging-motion 核对表一致）",
    "suggestion": "BenchButton 增加可选参数 bool Focusable=true（写入 .IsFocusable(Focusable)），PatchButton387 传 false。按下时焦点改落到可聚焦的 HUD 本体：演练预览照常处理 Esc/C/X，其余键冒泡到游戏视口；完整点击后交回视口的逻辑不变。不改布局、命令、键位、动效或存档。旧演练窗格的 Cmd 按钮机制相同，属其它演练范围，是否一并处理由 Codex 决定。",
    "verify": "MAIN388 两档实拍各加一步：按下—移出—松开后按 Enter 与空格，命令不执行，上升正常",
    "evidence": sorted({v for k, v in refs.items() if k in ("benchFocusable", "slateMouseDownFocus", "slateMouseDownFocusCall", "buttonFocusable", "buttonReleaseOutside", "patchClickFocus",
                                                         "practicePreviewKeys", "practicePreviewRest", "acceptEnter", "acceptSpace", "buttonAcceptDown", "buttonAcceptUpClick", "practiceSpaceVertical")}),
    "reproducedHere": False, "basis": "现装源码与本机 UE 5.8 源码的确定路径；本机未运行客户端（只读，不占 GPU）",
}
backup = [   # same path: end state, reduced motion, focus, keys
    {"screen": "开始界面", "frames": ["return"], "reduced": "「减少动态效果　开/关」在此切换并保存，文字直接写明开关状态",
     "focus": "菜单项（焦点框）", "keys": "↑↓、Tab/Shift+Tab 移动；Enter/空格 选择；Esc 只关闭制作信息；F8 报告问题", "refs": [refs["titleKeys"], refs["titleFocusTarget"]]},
    {"screen": "演练运行中", "frames": ["depart", "damaged", "balanced", "enroute", "blocked", "permission", "console", "taken", "isolating", "isolated", "bypass", "limited", "near"],
     "reduced": "MAIN388 两条装饰只画、不占位、不接收点击；减少动态开时不画，终态与默认动效结束相同，即同一组原图", "focus": "游戏视口",
     "keys": "Esc 暂停；Enter 与 Tab 无可见变化（工作台在开始界面状态下不可用，详情不切换）；空格为上升；C/X 照旧。例外见 F388-01",
     "refs": [refs["drillReducedShared"], refs["feedbackHitInvisible"], refs["enterBinding"], refs["tabBinding"], refs["benchBlockedWhilePaused"], refs["practiceSpaceVertical"]]},
    {"screen": "暂停卡", "frames": ["paused"], "reduced": "暂停即停止全部提示，恢复不补播；两种设置下画面相同", "focus": "不变（经按钮暂停则为视口）",
     "keys": "Esc 继续，连发忽略；Enter/空格 不会按到「继续」（焦点不在按钮上，F388-01 情形除外）", "refs": [refs["drillStopLifecycle"], refs["auditEsc"]]},
    {"screen": "重新演练后的首帧", "frames": ["depart"], "reduced": "提示复位，首帧只显示终态", "focus": "游戏视口", "keys": "同演练运行中", "refs": [refs["commandRebuild"]]},
    {"screen": "结果卡", "frames": ["arrived", "locker", "missed"], "reduced": "结果出现即停止提示；两种设置下画面相同", "focus": "游戏视口", "keys": "Esc 无可见变化；三个出口仅鼠标",
     "refs": [refs["drillStopLifecycle"]]},
    {"screen": "返回后的开始界面", "frames": ["return"], "reduced": "设置保持", "focus": "下一帧回到原菜单项", "keys": "同开始界面", "refs": [refs["titleFocusTick"], refs["titleFocusTarget"]]},
]
out = {"task": "MAIN388 给Claude（先行）: continuous path + backup", "client": INDEX["executableSHA"], "index": {"path": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX)},
       "frames": {t: {v: frame(t, v) for v in ("depart", "damaged", "balanced", "enroute", "blocked", "permission", "console", "taken", "isolating", "isolated", "bypass", "limited",
                                                "paused", "near", "arrived", "locker", "missed", "return")} for t in ("720", "1080")},
       "syntheticBlockedProbe": "hud-blocked（Codex 标注的合成受阻/演练时钟探针）", "path": path,
       "summary": {"duplicateExplanations": 0, "exitProblems": 0, "focusProblems": 1}, "findings": [finding], "backup": backup, "sourceFiles": files,
       "installedProvenance": installed, "installedNote": "部分文件因 MAIN388 进行中已改动；BenchButton 两行在 MAIN387 前备份与当前工作区逐字相同，现装 b5f544f9 同为可聚焦按钮"}
os.makedirs(os.path.join(W, "data"), exist_ok=True)
json.dump(out, open(os.path.join(W, "data", "flow388.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("U12R_FLOW388 refs", len(refs), "files", len(files), "findings", len(out["findings"]), "frames verified", len(INDEX["images"]))
for k, v in sorted(refs.items()): print("  ", k, v)
