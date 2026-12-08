# ART-UI-12 (Claude): writes the state / command map (command-map.md) and the Slate parameters (data/slate-layout.json) from the same
# spec the page uses, plus what the checks measured (shots, occlusion, interaction). Nothing here is hand-copied from the page.
# Usage: python u12_docs.py <游戏 root> <source dir> <work dir>
import sys, os, json, hashlib
ROOT, SRC, W = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
SP = J(SRC, "u12_spec.json"); B = J(W, "bases", "bases.json"); ME = J(W, "data", "keep-measured.json"); OC = J(W, "data", "hud-occlusion.json")
CK = J(W, "data", "checks.json"); SH = J(W, "shots", "shots.json"); L = SP["L"]; C = SP["copy"]
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-patrol-practice-main383.json")
RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md"); IDX = os.path.join(UL, "Automation", "Evidence", "Review385", "originals-for-claude.json")
# ---------------- geometry (SU on the 1920 x 1080 canvas; 720 px = SU x 2/3) ----------------
m, H, CW = L["margin"], 1080, 1920
st = [m, H - m - L["status"]["h"], m + L["status"]["w"], H - m]
rowY = H - m - L["row"]["h"]; x = st[2] + L["row"]["gapFromStatus"]; slots = {}
for k in ("trim", "step", "take", "exit"): slots[k] = [x, rowY, x + L["row"]["widths"][k], H - m]; x += L["row"]["widths"][k] + L["row"]["gap"]
srY = st[3] - L["status"]["rowBottom"] - L["statusRow"]["h"]; x = st[0] + L["pad"]; srow = {}
for k in ("locker", "view", "pause"): srow[k] = [x, srY, x + L["statusRow"]["widths"][k], srY + L["statusRow"]["h"]]; x += L["statusRow"]["widths"][k] + L["statusRow"]["gap"]
cd = L["card"]; cx = CW - m - cd["w"]; pc = [cx, H - m - cd["pauseH"], CW - m, H - m]; rc = [cx, H - m - cd["resultH"], CW - m, H - m]
rowB = H - m - cd["bottom"] - L["row"]["h"]; x = cx + L["pad"]; items = []
for it in cd["items"]: items.append((it, [x, rowB, x + it["w"], rowB + L["row"]["h"]])); x += it["w"] + cd["btnGap"]
resume = [cx + L["pad"], rowB - cd["rowGap"] - L["row"]["h"], cx + L["pad"] + cd["resumeW"], rowB - cd["rowGap"]]
px = lambda r: [round(v * 2 / 3, 1) for v in r]
pt = lambda p, s: round(p * 4 / 3 * s)
font = lambda p: {"pt": p, "weight": "Bold" if p >= 26 else "Medium" if p >= 18 else "Regular", "ppem1080": pt(p, 1), "ppem720": pt(p, 2 / 3), "line1080": round(pt(p, 1) * 1.172), "line720": round(pt(p, 2 / 3) * 1.172)}
chip = lambda s: [s[0], rowY - L["chip"]["gap"] - L["chip"]["h"], s[2], rowY - L["chip"]["gap"]]
EL = [
 {"id": "status", "widget": "SBox(WidthOverride 476, HeightOverride 168) > SBorder(panel_solid, tint #c9caca, Padding(20,14,20,16)) > SVerticalBox",
  "slot": "Root HAlign_Left VAlign_Bottom Padding(24,0,0,24)", "rect1080": st, "rect720px": px(st), "present": "always while the patch drill runs"},
 {"id": "status.stage", "widget": "STextBlock Text_Lambda", "font": font(L["pt"]["stage"]), "width": L["status"]["w"] - 2 * L["pad"],
  "text": "Result!=Pursuing: FirstShot==HullHit ? (Limited ? '%s' : Isolated|Bypassing ? '%s' : '%s') in Secondary : empty; FirstShot!=HullHit: '%s'; Standby, or EnRoute&&CrewBlocked, or Permission&&RepairKits<=0: '%s' in Loss; EnRoute '%s'; Permission OperatorAtConsole ? '%s' : '%s'; Isolating '%s'; Isolated '%s'; Bypassing '%s'; Limited '%s'"
          % (C["limited"], C["isolated"], C["damaged"], C["depart"], C["damaged"], C["enroute"], C["taken"], C["arrived"], C["isolating"], C["isolated"], C["bypassing"], C["limited"])},
 {"id": "status.drive", "widget": "SHorizontalBox of three STextBlock runs (Text_Lambda + ColorAndOpacity lambda), separators U+3000", "font": font(L["pt"]["drive"]),
  "text": "'左推 {pct}%' Loss if Port<1 | '右推 {pct}%' + '（配平）' on the side held down by Balanced, Loss if Starboard<1 | '{Hauler.Velocity.Size():.0f} m/s'; pct = round(100 x (Balanced ? min(Port,Starboard) : side)) as WFDriveReadout::Side"},
 {"id": "status.locker", "widget": "BenchButton", "rect1080": srow["locker"], "rect720px": px(srow["locker"]), "command": "patch:locker", "caption": "LockerView ? '%s' : '%s'" % (C["lockerOut"], C["lockerIn"]), "present": "always", "enabled": "always (no guard, GameRuntime.cpp:142)"},
 {"id": "status.view", "widget": "BenchButton", "rect1080": srow["view"], "rect720px": px(srow["view"]), "command": "patch:view", "caption": "ConsoleView ? '%s' : '%s'" % (C["viewOut"], C["viewConsole"]), "present": "always", "enabled": "always (no guard, GameRuntime.cpp:143)"},
 {"id": "status.pause", "widget": "BenchButton, key hint in the workbench format 'caption   key' (Workbench298.inl:821)", "rect1080": srow["pause"], "rect720px": px(srow["pause"]), "command": "practice:pause", "caption": C["pause"],
  "present": "!Paused && Result==Pursuing; otherwise an empty SBox of the same size", "enabled": "always"},
 {"id": "row", "widget": "SHorizontalBox of four fixed columns, each an SVerticalBox: chip SBox(h 36) / 8 / button SBox(h 47); a column with nothing to show is an empty SBox (SNullWidget) of the same size",
  "slot": "Root HAlign_Left VAlign_Bottom Padding(516,0,0,24) (right of the status card, never centred: no overlap on narrow canvases)"},
 {"id": "row.trim", "rect1080": slots["trim"], "rect720px": px(slots["trim"]), "commands": ["practice:balance", "practice:fullthrust"], "caption": "Balanced ? '%s' : '%s'" % (C["fullthrust"], C["balance"]),
  "present": "Result==Pursuing && FirstShot==HullHit (ClientHUD.cpp:792-794)", "enabled": "!Paused"},
 {"id": "row.step", "rect1080": slots["step"], "rect720px": px(slots["step"]), "commands": ["patch:dispatch", "patch:authorize", "patch:bypass"],
  "caption": "Standby '%s' | Permission '%s' | Isolated '%s'" % (C["dispatch"], C["authorize"], C["bypass"]), "present": "hit block && Stage in {Standby, Permission, Isolated} (ClientHUD.cpp:795-797)",
  "enabled": "!Paused; Permission also RepairKits>0 (the runtime guard also needs OperatorAtConsole||CrewPresent: CrewPresent is not a listed field, the guard stays final)"},
 {"id": "row.take", "rect1080": slots["take"], "rect720px": px(slots["take"]), "command": "patch:take", "caption": C["take"], "present": "hit block && !OperatorAtConsole && Stage!=Limited (ClientHUD.cpp:798)", "enabled": "!Paused"},
 {"id": "row.exit", "rect1080": slots["exit"], "rect720px": px(slots["exit"]), "command": "practice:patch", "caption": C["restart"],
  "present": "hit block && Stage==Permission && RepairKits<=0 && !Paused (the one executable exit beside the refused step; the run cannot gain a kit)", "enabled": "always"},
 {"id": "row.chip", "widget": "SBorder (panel_solid, 1 px Loss outline) + STextBlock Loss", "font": font(L["pt"]["chip"]),
  "rect1080": {"over take": chip(slots["take"]), "over step": chip(slots["step"])}, "rect720px": {"over take": px(chip(slots["take"])), "over step": px(chip(slots["step"]))},
  "text": "EnRoute && CrewBlocked: '%s' over take | Permission && RepairKits<=0: '%s' over step" % (C["blocked"], C["noKits"]), "present": "only then; otherwise the column top is empty"},
 {"id": "pauseCard", "widget": "SBox(560 x 230) > SBorder(panel_solid, tint #c9caca)", "slot": "Root HAlign_Right VAlign_Bottom Padding(0,0,24,24); canvas width < %d SU: bottom padding 24+%d (above the action row and its chips)" % (cd["narrowBelowW"], cd["lift"]),
  "rect1080": pc, "rect720px": px(pc), "present": "Paused && Result==Pursuing", "title": {"text": C["pauseTitle"], "font": font(L["pt"]["title"])}, "keys": {"text": C["keys"], "font": font(L["pt"]["keys"]), "color": "Secondary"},
  "buttons": [{"caption": C["resume"], "command": "practice:pause", "rect1080": resume, "rect720px": px(resume), "primary": True}] +
             [{"caption": C[it["caption"]], "command": it["cmd"], "rect1080": r, "rect720px": px(r)} for it, r in items]},
 {"id": "resultCard", "widget": "SBox(560 x 139) > SBorder(panel_solid, tint #c9caca)", "slot": "same slot as pauseCard", "rect1080": rc, "rect720px": px(rc), "present": "Result!=Pursuing (outranks Paused)",
  "title": {"text": {k: v for k, v in C["result"].items()}, "font": font(L["pt"]["title"]), "color": "Good for Patrol / LostContact, Loss otherwise"},
  "buttons": [{"caption": C[it["caption"]], "command": it["cmd"], "rect1080": r, "rect720px": px(r), "primary": it["cmd"] == "practice:patch"} for it, r in items],
  "note": "the three run-ending buttons sit exactly where the pause card has them; no score, reward, payment or repair verdict"},
]
LAYOUT = {"id": "ART-UI-12-P0", "task": "MAIN383 contract, MAIN385 chase camera", "kind": "patch drill compact HUD + pause / result pages (design candidate)", "candidateOnly": True,
 "unrealVerified": False, "gpuVerified": False, "installed": False,
 "units": {"reference": [1920, 1080], "dpiRule": "ShortestSide: 1280x720 -> 2/3, 1920x1080 -> 1; the Slate canvas is 1920 x 1080 SU at both", "fontPxPerPt": 1.3333, "lineFactor": 1.172},
 "replaces": "WayfarerClientHUD.cpp:711-803 (Pane298 drill pane, top-left) only while PursuitPractice.IsSet() && Patch.IsSet(); every other drill keeps the installed pane",
 "theme": {"plate": "panel_solid tinted #c9caca (Pane298)", "text": "#e9efed", "secondary": "#a7b6b8", "loss": "#ff8a72", "good": "#5fd3c3", "primary": "#ffb547 / ink #231705",
           "action": "#142024 @0.9, stroke #4e6c72", "off": "#131c1f / stroke #2c3a3f / ink #56686c", "button": font(L["pt"]["button"])},
 "elements": EL,
 "amber": "at most one Primary BenchButton while running and not paused, first match: trim when Port<1 && !Balanced; the enabled step; the exit beside a chip (take when blocked, restart when no kit); in Limited the view control that returns outside (离开备件柜 / 查看船外). Pause card: 继续   Esc. Result card: 重新演练.",
 "structureKey": ["Paused", "Result", "FirstShot==HullHit", "Balanced", "Stage", "OperatorAtConsole", "RepairKits>0", "CrewBlocked (latched: only after it held >= 0.5 s of P.Elapsed, and only while Stage==EnRoute)",
                  "LockerView", "ConsoleView", "Port<1", "canvas width < %d SU" % cd["narrowBelowW"]],
 "input": ["every drill control is a BenchButton (Workbench298.inl:136): its OnMouseButtonDoubleClick swallows the second press, a plain Button() would turn it into a click",
           "absent controls are fixed-size SBox[SNullWidget], never Hidden / Collapsed buttons: ClickAudit (ClientHUD.cpp:246) ignores visibility, and a hidden pre-hit patch:dispatch would make WayfarerPatch323Audit.inl:23 fail",
           "after a drill click: FSlateApplication::SetAllUserFocusToGameViewport() (or a non-focusable BenchButton) so Space / Enter / Tab never press a focused control and C / X / Esc keep reaching the character",
           "Esc = practice:pause (ClientHUD.cpp:231), auto-repeat ignored; focus loss pauses (GameRuntime.cpp:121)"],
 "keepClear": {"rule": ME["rule"], "review385Index": ME["indexSha256"], "hudTop1080": min(pc[1], st[1], chip(slots["take"])[1]),
               "tiers": {t: {"ship": v["ship"], "keepUnionAll": v["keepUnionAll"], "keepUnionInclSilhouettes": v["keepUnionInclSilhouettes"]} for t, v in ME["tiers"].items()}}}
os.makedirs(os.path.join(W, "data"), exist_ok=True)
json.dump(LAYOUT, open(os.path.join(W, "data", "slate-layout.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
# ---------------- command-map.md ----------------
def hud_of(key):
    els = SH["rects"][key]; t = [e for e in els if e["cls"] == "t"]; b = [e for e in els if e["cls"].startswith("btn")]; ch = [e for e in els if e["cls"] == "chip"]
    card = [e for e in b if e["x0"] >= cx - 1]; row = [e for e in b if e not in card and e["cmd"] not in ("patch:locker", "patch:view", "practice:pause")]
    side = [e for e in b if e not in card and e["cmd"] in ("patch:locker", "patch:view", "practice:pause")]
    cap = lambda e: ("**%s**" % e["text"].replace("   ", " ")) if e["style"] == "confirm" else ("~~%s~~" % e["text"]) if e["style"] == "off" else e["text"].replace("   ", " ")
    status = [e for e in t if e["x0"] < st[2]]; cards = [e for e in t if e["x0"] >= cx - 1]
    return (status[0]["text"] if len(status) > 1 else "（空）"), status[-1]["text"], " ／ ".join(cap(e) for e in sorted(row, key=lambda e: e["x0"])) or "—", \
           " ／ ".join(e["text"] for e in ch) or "—", " ／ ".join(cap(e) for e in sorted(side, key=lambda e: e["x0"])), \
           (cards[0]["text"] + "：" + " ／ ".join(cap(e) for e in sorted(card, key=lambda e: (e["y0"], e["x0"])))) if card else "—"
base = {r["id"]: r for r in B if r["tier"] == "720"}
lines = ["# ART-UI-12 推进舱抢修演练 · 状态与命令映射（P0 候选）", "",
 "## 依据", "",
 "- 契约 `Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json`（SHA `%s`）；MAIN385、MAIN386「给Claude」；《玩家界面文案必读》（`%s`）。" % (sha(CON)[:16] + "…", sha(RULES)[:8]),
 "- MAIN386 正在把三灯接成白色：接近时按 1.2 s 周期闪，进入后常亮，错过后转暗；灯位不变。本稿只避让灯位，不依赖灯色。同版原图到后，按路径和 SHA 换底图，再复跑遮挡比对。",
 "- 原图：`Automation/Evidence/Review385/originals-for-claude.json`（`%s…`），terminal-r2 普通 Shipping `2ba44b08…`，生产追尾机位（船体局部后 40 m、上 11 m、俯 9°、FOV 64）。每档 9 张中用 8 张；`practice-return` 与 `practice-arrived` 同时刻、同机位，未用。" % sha(IDX)[:8],
 "- 现装依据：演练面板 `WayfarerClientHUD.cpp:711-803`；命令 `WayfarerGameRuntime.cpp:125-160`；抢修守卫 `WayfarerPursuit.cpp:348-369`（`FPractice::PatchCommand`）；`BenchButton` `WayfarerWorkbench298.inl:136`；Esc `WayfarerClientHUD.cpp:231`；失焦暂停 `WayfarerGameRuntime.cpp:121`。", "",
 "## 布局", "",
 "- 左下状态卡（%d×%d SU）：状态行 %d pt、推进读数 %d pt、`查看备件柜`／`查看检修台`／`暂停   Esc`。" % (L["status"]["w"], L["status"]["h"], L["pt"]["stage"], L["pt"]["drive"]),
 "- 状态卡右侧动作行：四个固定列（配平、步骤、接手、出口），从左对齐，不居中；没有动作的列留空，不重排、不藏可点控件。原因条只出现在对应按钮正上方。",
 "- 右下暂停页（%d×%d）和结果页（%d×%d）：两页的「重新演练／其他演练／返回开始界面」位置完全相同；暂停时动作行留在原处，变灰。" % (cd["w"], cd["pauseH"], cd["w"], cd["resultH"]),
 "- HUD 最高点在 y=%d SU（720 下 %d px）。接应灯、灯架和船体都在它上方或旁边，见下文“遮挡”。" % (LAYOUT["keepClear"]["hudTop1080"], round(LAYOUT["keepClear"]["hudTop1080"] * 2 / 3)), "",
 "## 状态 × 画面（1080 实测；**粗体**为唯一琥珀，~~删除线~~为不可点）", "",
 "| 契约状态 | 样板状态 | 状态行 | 推进读数 | 动作行 | 原因条 | 状态卡按钮 | 暂停／结果页 | 底图 |", "|---|---|---|---|---|---|---|---|---|"]
for g in SP["groups"]:
    for sid in g["states"]:
        s1, dr, row, ch, side, card = hud_of("1080/" + sid); lab = SH["base"]["1080/" + sid]["label"]
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (g["title"], SP["state"][sid]["title"], s1, dr, row, ch, side, card, lab))
lines += ["", "两档文字、按钮和位置相同（720 = 1080 × 2/3），档位切换核对见“检查”。底图标注只在审阅栏出现，玩家图不带标注。", "",
 "## 命令映射（只用现有 12 个命令，不新增键位、命令、字段）", "",
 "| 命令 | 按钮 | 位置 | 何时出现 | 何时可点（与现装守卫一致） | 守卫源 |", "|---|---|---|---|---|---|",
 "| `practice:balance` / `practice:fullthrust` | %s／%s | 动作行第 1 列 | 未出结果且已中弹 | 未暂停 | GameRuntime.cpp:147-151 |" % (C["balance"], C["fullthrust"]),
 "| `patch:dispatch` | %s | 第 2 列 | Standby | 未暂停（守卫另需中弹、左推<1、非 Limited） | Pursuit.cpp:350-355 |" % C["dispatch"],
 "| `patch:authorize` | %s | 第 2 列 | Permission | 未暂停且柜内有包（守卫另需接手或轮机员在场） | Pursuit.cpp:361-364 |" % C["authorize"],
 "| `patch:bypass` | %s | 第 2 列 | Isolated（只在玩家接手路线出现） | 未暂停（守卫另需已接手） | Pursuit.cpp:365-367 |" % C["bypass"],
 "| `patch:take` | %s | 第 3 列 | 未接手且未到 Limited | 未暂停 | Pursuit.cpp:356-360 |" % C["take"],
 "| `practice:patch`（出口） | %s | 第 4 列 | Permission 且柜内无包、未暂停 | 始终 | GameRuntime.cpp:159 |" % C["restart"],
 "| `patch:locker` | %s／%s | 状态卡 | 始终 | 始终（暂停和结果后也可切） | GameRuntime.cpp:142 |" % (C["lockerIn"], C["lockerOut"]),
 "| `patch:view` | %s／%s | 状态卡 | 始终 | 始终 | GameRuntime.cpp:143 |" % (C["viewConsole"], C["viewOut"]),
 "| `practice:pause` | %s／%s | 状态卡／暂停页；Esc | 运行中（暂停页里是“继续”） | 始终；Esc 自动重复忽略 | GameRuntime.cpp:131；ClientHUD.cpp:231 |" % (C["pause"].replace("   ", " "), C["resume"].replace("   ", " ")),
 "| `practice:patch` | %s | 暂停页／结果页 | 暂停或出结果 | 始终 | GameRuntime.cpp:159 |" % C["restart"],
 "| `practice:light` | %s | 暂停页／结果页 | 暂停或出结果 | 始终（进入轻载演练，不是选择页） | GameRuntime.cpp:159 |" % C["other"],
 "| `practice:back` | %s | 暂停页／结果页 | 暂停或出结果 | 始终 | GameRuntime.cpp:130 |" % C["back"], "",
 "HUD 只读契约列出的字段：`P.Elapsed`、`P.Paused`、`P.Run.Result`、`P.Run.Hauler.Velocity.Size()`、`TwinDrive.Port/Starboard/Balanced/FirstShot`、`Patch.Stage/CrewBlocked/OperatorAtConsole/RepairKits/LockerView/ConsoleView`。", "",
 "## 文案改动（现装 → 本稿）", "", "| 位置 | 现装 | 本稿 | 理由 |", "|---|---|---|---|"]
lines += ["| %s | %s | %s | %s |" % (c["where"], c["installed"], c["now"], c["why"]) for c in SP["installed"]["changes"]]
lines += ["", "按钮文字全部沿用现装。暂停和结果页只用 `practice:pause/patch/light/back`。结果页只写真实 Result，不出现得分、奖励、付费或“已修好”。进入接应区时状态卡写「左推进限功运行」，临修与彻修分开。", "",
 "## Slate 实现要点", "",
 "- 参数见 `data/slate-layout.json`：锚点、尺寸、字体、出现与可点条件、琥珀顺序、StructureKey、输入规则。",
 "- 所有演练按钮用 `BenchButton`，它会吞掉双击的第二下。不出现的控件用固定尺寸 `SBox[SNullWidget]`，不用 Hidden／Collapsed 按钮：`ClickAudit` 不看可见性，隐藏的受击前 `patch:dispatch` 会让 `WayfarerPatch323Audit.inl:23` 失败。",
 "- 点击后 `SetAllUserFocusToGameViewport()`，使空格、回车、Tab 不会按到焦点按钮，C、X、Esc 照常到角色。",
 "- `CrewBlocked` 只在 EnRoute 内、持续 ≥0.5 s（按 `P.Elapsed`）后才进入 StructureKey，避免标志抖动时按钮在指针下重建。",
 "- 画布窄于 %d SU（16:10、4:3）时，暂停／结果页上移 %d SU，留在动作行和原因条上方。" % (cd["narrowBelowW"], cd["lift"]), "",
 "## 遮挡（Review385 原图实测）", ""]
for t, v in ME["tiers"].items():
    ins = sum(1 for l in v["lamps"] if l["status"].startswith("inside")); hid = [l["lamp"] for l in v["lamps"] if l["status"].startswith("hidden")]
    sep = sorted(set(l["lamp"] for l in v["lamps"] if l["status"].startswith(("no separate", "not visible"))))
    lines.append("- %s：左右灯 %d 次实测光晕都在原留空框内；%s 被现装左上面板遮住（沿用右灯镜像估计）；顶灯 %s 无独立光晕或不可见，保留原框。船体框 %s。" % (t, ins, "、".join(sorted(set(hid))) or "无", "、".join(sep) or "无", v["ship"]))
lines += ["- 全部状态、两档的 HUD 元素逐一对比每盏灯的留空框、全机位并集（含灯架）和船体框：%d 次比对，重叠 %d。" % (OC["checked"], len(OC["overlaps"])),
 "- 室外底图把现装面板区域填成周围的太空背景色；47.72 s 左灯架上部原被面板遮住，原图没有这部分像素，不补画。检修台和备件柜视图把面板区域模糊进场景。", "",
 "## 检查", "",
 "- 交互（`data/checks.json`）：%d 项，失败 %d。覆盖：13 个预设、两档各 %d 个可达状态的守卫一致性、单琥珀、无重叠点击区和 720 字号下限（主文 ≥14 px，次要 ≥12 px）；%d 次真实双击，每次只执行一次，落点为空 %d 次、同族 %d 次；按住 Esc；失焦；结果页；暂停页与结果页按钮同位；四条完整流程（轮机员、接手、受阻后接手、错过）；档位切换；4:3 与 16:10 窄屏。" % (
    CK["checks"], len(CK["failures"]), CK["counts"].get("reachable720", 0), CK["counts"].get("dblclick", 0), CK["counts"].get("landing:empty", 0), CK["counts"].get("landing:same", 0)),
 "- 玩家图（`shots/`）：%d 张，页面错误 %d，文字溢出 %d。" % (len(SH["shots"]), len(SH["errors"]), sum(1 for v in SH["rects"].values() for e in v if e["overflow"])), "",
 "## 缺口（列出，不自行补规则）", "",
 "- 到接应区的距离或剩余时间：本演练没有可读字段，不显示。现装其它演练的「距保护区」是另一套字段和名字。",
 "- 抢修进度：隔离 2 s、旁路 4 s 的进度字段未列入契约，只显示阶段。",
 "- `CrewPresent` 未列入：HUD 按现装规则启用「领用抢修包」，最终以守卫为准。",
 "- 暂停原因：Esc 和失焦都显示「演练已暂停」，无法区分。",
 "- 离开检修台：没有释放接手的命令；视图按钮只切镜头。",
 "- 错过原因：结果只有 MissedGate，没有偏离量；结果页不解释。",
 "- 键位：配平、派工、领用、旁路、接手、重新演练、返回都没有键，只有 Esc。本稿不加键。",
 "- 右推进中弹：现装文案只写左推进。本演练固定打左舱，未做右舱变体。",
 "- 柜内无抢修包：一次演练最多用 1 包、开局 2 包，正常流程到不了，只用测试夹具验证。",
 "- 区域名：现装同时有接应区、巡逻区、保护区。本稿统一为接应区，请确认。",
 "- 4:3、16:10 只验证了布局不重叠；没有对应原图，灯位未核。",
 "- 顶灯：Review385 原图里没有独立光晕（17.60、25.10 s）或看不见（46.70 s），保留 Review383 的原留空框。MAIN386 白灯接入后应能看见，到图再核。", "",
 "## 范围外", "",
 "- 其它演练沿用现装面板。N374-01 不在本包，随下一次实际 UI-11 交付合并。",
 "- 未改 Unreal、Unity、存档或冻结包；未重渲、未出长片；三项验证标记均为 false。"]
open(os.path.join(W, "command-map.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("U12_DOCS map lines", len(lines), "layout elements", len(EL))
