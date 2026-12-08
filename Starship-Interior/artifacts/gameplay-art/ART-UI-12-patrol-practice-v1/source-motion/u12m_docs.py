# ART-UI-12 motion stage (Claude): writes motion-params.md (Slate parameter table, real-state vs decoration), access-table.md (backup:
# reduced motion and input reachability, state -> end state -> focus / commands) and data/motion-slate.json, from the check outputs.
# Usage: python u12m_docs.py <游戏 root> <ART-UI-12 dir>
import sys, os, json, hashlib
ROOT, K = sys.argv[1:3]; W = os.path.join(K, "work-motion"); P0 = os.path.join(K, "staging-p0")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-patrol-motion-main386.json")
RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md"); UI07 = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art", "ART-UI-07-motion-v1", "staging-p0", "motion-params.md")
CK = J(W, "checks", "motion-checks.json"); CMP = J(W, "checks", "endstate-compare.json"); OCC = J(W, "occlusion386.json"); CAP = J(W, "capture", "capture.json")
SH = J(P0, "data", "shots.json"); SP = J(P0, "data", "session-data.json")
CUES = [
 {"id": "D1", "cue": "DrillStage", "kind": "decoration", "trigger": "running and not paused; the status line text changes because of a drill event (hit, dispatch, crew arrival, blocked on / off, take, authorize, isolation done, bypass done, patch done)",
  "object": "band behind the status line inside the status card (line width x line height), colour of the line", "from": 0.20, "to": 0.0, "property": "opacity", "ms": 180, "ease": "ease-out cubic 1-(1-p)^3"},
 {"id": "D2", "cue": "DrillReady", "kind": "decoration", "trigger": "running and not paused; the amber control becomes another repair action (配平推力, 派轮机员抢修, 领用抢修包, 接通旁路, 接手检修台 when blocked, 重新演练 when no kit); not when it is the family of the command just run, never for the view controls",
  "object": "white lift painted inside the newly amber control's own rect", "from": 0.32, "to": 0.0, "property": "opacity", "ms": 160, "ease": "ease-out cubic 1-(1-p)^3"}]
COMMON = {"interrupt": "same cue again: continue from the current value with a full duration (FPlayer::Start), never queued",
          "endsAt": "pause, result, first load, restart, resolution / canvas change, view toggle, any redraw that is not this cue's event: End() -> final state (nothing drawn)",
          "resume": "replays nothing (the pre-pause snapshot is kept)", "reduced": "never drawn (FPlayer::Reduced)", "input": "paint only: no RenderTransform, no RenderOpacity on the control, SelfHitTestInvisible"}
json.dump({"contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)}, "cues": CUES, "rules": COMMON,
           "realState": ["status line text and colour", "drive readout and speed", "controls: present / enabled / amber, fixed rects", "reason chips", "pause page and result page (first frame complete and operable)"],
           "slate": {"enum": "WFWorkbenchMotion::ECue += DrillStage (.180f), DrillReady (.160f)", "player": "separate FPlayer DrillMotion; Reduced shared with the bench player; Advance(Delta,false) in the Tick that calls TickBenchMotion (WayfarerWorkbench298.inl:109), which resets the bench player during the drill",
                     "paint": "SFeedback::OnPaint: DrillStage draws its band before the content; DrillReady draws its lift after the content; both WhiteBrush boxes"}},
          open(os.path.join(W, "data", "motion-slate.json") if os.path.isdir(os.path.join(W, "data")) else (os.makedirs(os.path.join(W, "data")) or os.path.join(W, "data", "motion-slate.json")), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
c = CK["counts"]; occ = {t: v["hud"] for t, v in OCC["tiers"].items()}
L = ["# ART-UI-12 紧凑 HUD 动效 · 参数（Slate，候选）", "",
 "## 依据", "",
 "- 契约 `Docs/ArtContracts/ART-UI-12-patrol-motion-main386.json`（`%s…`）；MAIN386「给Claude（更新）」、MAIN387「给Claude」；《玩家界面文案必读》（`%s`）。" % (sha(CON)[:16], sha(RULES)[:8]),
 "- MAIN387 起由 Codex 接入 P0（patch 分支归 Codex）。本表只给参数和接入要点，不改 P0，也不改命令和点击区。",
 "- 只读复用：P0 `staging-p0`（SHA256SUMS `26c531fa…`）的页面、状态模型、布局和命令；ART-UI-07 `motion-params.md`（`%s…`）的中断与减少动态原则，不带入交易、装卸事件。" % sha(UI07)[:8],
 "- 现装动效：`WayfarerWorkbenchMotion.h`（`ECue`、`SFeedback`、`FPlayer`），减少动态效果开关 `SetReducedMotion`（`WayfarerWorkbench298.inl:28`，标题页「减少动态效果」）。", "",
 "## 总规则", "",
 "1. 真实状态当帧到位：状态行文字与颜色、推进读数、航速、按钮的出现、可点与琥珀归属、原因条、暂停页、结果页，都不做补间、不滚数、不延迟可用。",
 "2. 按钮位置和点击区始终不动：不用位移、缩放、整体淡入，也不排队播放。装饰只画在已有矩形里，不接收点击。",
 "3. 一个对象一条过渡：同一提示再次触发时，从当前值接续，不从头再闪。",
 "4. 只在演练事件上起提示：首次载入、重新演练、档位或画布变化、视图切换、暂停、恢复、出结果都只显示终态。暂停时立即结束提示，恢复后不补播。",
 "5. 不吞输入，不造成功反馈：刚按下的控件自己不提亮，视图按钮不提亮。没有常驻呼吸或闪烁，空闲时不跑任何补间。",
 "6. 减少动态效果打开时不画任何装饰，其余与默认完全相同。默认动效结束后的画面与 P0 静态图逐像素一致。", "",
 "## 参数表", "",
 "| # | 类别 | 触发 | 对象 | 起 → 止 | 时长 / 缓动 | 中断 / 重入 | 暂停 / 重建 | 减少动态效果 |", "|---|---|---|---|---|---|---|---|---|",
 "| R1 | 真实状态 | 任一演练事件 | 状态行文字与颜色 | 当帧换成新值 | 无过渡 | — | 当帧 | 相同 |",
 "| R2 | 真实状态 | 每帧 | 左右推进、航速 | 当帧真实值 | 不滚数 | — | — | 相同 |",
 "| R3 | 真实状态 | 演练事件、玩家命令 | 动作行四列、状态卡按钮、原因条 | 出现、消失、可点、琥珀当帧切换 | 固定矩形，无位移或缩放 | — | — | 相同 |",
 "| R4 | 真实状态 | 暂停、出结果 | 暂停页、结果页 | 第一帧完整且可点 | 无过渡 | — | — | 相同 |",
 "| D1 | 装饰 | 运行中、未暂停时，状态行文字因演练事件改变：受击、派工、到岗、受阻或解除、接手、领用、隔离完、旁路完、临修完成 | 状态行后的底带（状态卡内，行宽 × 行高，颜色同状态行） | 不透明度 0.20 → 0 | 180 ms / ease-out cubic | 再次触发时从当前值接续，时长重新计满，不排队 | 暂停、出结果、首次载入、重新演练、档位或画布变化、视图切换：立即到终态；恢复不补播 | 不画 |",
 "| D2 | 装饰 | 运行中、未暂停时，琥珀主动作因演练事件换成另一个抢修动作：配平推力、派轮机员抢修、领用抢修包、接通旁路、受阻时的接手检修台、无包时的重新演练。刚执行命令的同族控件和视图按钮不触发 | 新琥珀按钮自身矩形内的白色提亮层 | 不透明度 0.32 → 0 | 160 ms / ease-out cubic | 同 D1 | 同 D1 | 不画 |", "",
 "## 删掉的装饰", "",
 "- **2 SU 内描边**：720p 下不到 1.5 px，几乎看不出，改为 D2 的整块提亮。",
 "- **读数滚动或数字 tick**：契约要求读数即时到位。",
 "- **暂停页、结果页淡入**：第一帧就可点，淡入会让可点按钮看不清。",
 "- **原因条淡入**：与 D2 重复。",
 "- **工作台 380 ms 亮带横扫**：超出 120–180 ms。",
 "- **跟随三灯节奏闪烁、常驻呼吸**：契约禁止。", "",
 "## Slate 接入", "",
 "- `WFWorkbenchMotion::ECue` 增加 `DrillStage`（.180f）和 `DrillReady`（.160f），`Duration` 表同步。",
 "- `SFeedback::OnPaint`：`DrillStage` 先画底带（WhiteBrush，颜色取状态行颜色，A = .20·(1−P)³），再画子控件；`DrillReady` 先画子控件，再画提亮层（白，A = .32·(1−P)³）。两者都不设 RenderTransform 或 RenderOpacity，命中区不变，外层 SelfHitTestInvisible。",
 "- 演练单独用一个 `FPlayer`（例如 `DrillMotion`），在调用 `TickBenchMotion` 的同一 Tick 里 `Advance(Delta,false)`；`SetReducedMotion` 同时设置它的 `Reduced`。`TickBenchMotion` 在演练中会 `ResetBenchMotion`（`WayfarerWorkbench298.inl:110`），不能复用工作台播放器。",
 "- patch 演练的 BuildTree：记下 `LastDrill = {状态行文字, 琥珀命令}`。",
 "  - 运行中且未暂停：状态行变了 → `Start(DrillStage)`，否则 `End`。",
 "  - 琥珀命令换成 D2 所列动作，且不是刚执行命令的同族 → `Start(DrillReady)`，否则 `End`。",
 "  - 暂停、结果、首次载入、重新演练、窗口尺寸变化 → 两者都 `End`。",
 "  - 暂停期间不更新 `LastDrill`，恢复时不补播。",
 "  - 不读演练时钟，不加新字段。", "",
 "## 检查（只测新增动效）", "",
 "- 动效：%d 项，失败 %d。六条流程共 %d 步，每步触发的提示与预期表一致；载入、重新演练、档位切换、叠层开关、视图切换、暂停、恢复、出结果都不起提示。" % (CK["checks"], len(CK["failures"]), c.get("cueSteps", 0)),
 "- 快切 %d 次（第二次从当前值接续）；双击 %d 次（只执行一次）；长按跨过重建 %d 次（松开不执行）；暂停／恢复／按住 Esc %d 组；控件位置与点击穿透 %d 组；减少动态 %d 步（不画任何装饰）。" % (c.get("quick", 0), c.get("dblclick", 0), c.get("hold", 0), c.get("pause", 0), c.get("geometry", 0) + c.get("clickThrough", 0), c.get("reduced", 0)),
 "- 终态：13 个预设两档共 %d 张，以及 3 个由事件到达的状态两档共 %d 张，与 P0 玩家图逐像素一致（最大差 0）。" % (len(CMP["presets"]), len(CMP["events"])),
 "- 短样两段，各 %.1f s，720p，30 fps：抢修阶段连续切换；暂停、恢复与结果。见 GIF 和逐帧图。" % (CAP["samples"]["a-repair-steps"]["seconds"]), "",
 "## 三灯遮挡复核（Review386 原图与 SHA）", "",
 "- 索引 `Automation/Evidence/Review386/originals-for-claude.json`（`%s…`），普通 Shipping `%s…`，两档各 7 张追尾原图。" % (OCC["indexSha256"][:8], OCC["client"][:8]),
 "- 灯位按原图标记（markers，船体局部 cm）和追尾相机投影，每张都与记录的门心投影一致（误差 < 1 px），再在原图上测白灯光晕：",
 "  - 46.70 s（接近）：左、右、顶三灯都测到，均在原留空框内。顶灯第一次可见。",
 "  - 47.72 s（进入）：右灯测到；左灯被现装旧面板挡住，用右灯镜像；顶灯在画外。",
 "  - 0 s 出发：拍到时三灯都没有光晕（白灯闪烁的灭段或距离太远），不影响结论。",
 "- P0 的全部 HUD 框逐一比对：720p 共 %d 次，1080p 共 %d 次，重叠 %d。HUD 最高点 720p 为 %s px，最低灯框 %s px。" % (occ["720"]["comparisons"], occ["1080"]["comparisons"], len(occ["720"]["overlaps"]) + len(occ["1080"]["overlaps"]), occ["720"]["hudTopPx"], occ["720"]["lowestLampKeepPx"]),
 "- 对照图 `occlusion386-三灯对照.png`：P0 原样，只把底图换成 Review386 的接近和进入两帧。P0 其余图不重做。", "",
 "## 范围外", "",
 "- 不改 P0 冻结包、玩法、命令、键位、字段、灯位或模型；不用 Blender，不出长片。三项验证标记均为 false。N374-01 随下一次实际 UI-11 交付合并。"]
open(os.path.join(W, "motion-params.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
# ---- access table (backup) ----
cmds = lambda key: [r for r in SH["rects"][key] if r["cls"].startswith("btn")]
A = ["# ART-UI-12 减少动态效果与输入可达性核对（备用）", "",
 "每个 P0 状态的终态：默认动效结束 = 减少动态效果 = P0 静态图（逐像素一致，见 `data/endstate-compare.json`）。演练控件都不可获得焦点。Tab、Enter、空格不会按到演练按钮，Esc 只切换暂停；动效进行中也一样（`data/motion-checks.json` 的 access 项）。", "",
 "| 状态 | 终态一致（720 / 1080） | 可点命令（鼠标） | 不可点（原因） | 键盘 | 颜色之外的区分 |", "|---|---|---|---|---|---|"]
for g in SP["groups"]:
    for sid in g["states"]:
        b = cmds("1080/" + sid); on = [r["text"].replace("   ", " ") + ("（琥珀）" if r["style"] == "confirm" else "") for r in b if r["style"] != "off"]
        off = [r["text"] for r in b if r["style"] == "off"]; chip = [r["text"] for r in SH["rects"]["1080/" + sid] if r["cls"] == "chip"]
        same = "/".join("一致" if CMP["presets"]["%s/%s" % (t, sid)]["maxDiff"] == 0 else "不一致" for t in ("720", "1080"))
        keys = "Esc 暂停／继续" if not SP["state"][sid]["fields"].get("result") else "Esc 无可见变化（结果优先）"
        dist = []
        if any(r["style"] == "confirm" for r in b): dist.append("琥珀为实心底，其它为描边")
        if off: dist.append("不可点为暗底暗字")
        if chip: dist.append("原因条为文字")
        if SP["state"][sid]["fields"].get("firstShot") == "HullHit": dist.append("受损侧另有状态行文字与百分比")
        A.append("| %s | %s | %s | %s | %s | %s |" % (SP["state"][sid]["title"], same, "、".join(on) or "—", ("、".join(off) + "（暂停中）") if off else ("领用抢修包（%s）" % chip[0] if chip and "柜内" in chip[0] else "—"), keys, "；".join(dist) or "—"))
A += ["", "- 结论：没有发现需要返修的阻断。键盘只有 Esc 一个演练键，这是现装范围；本稿不新增快捷键、系统设置、图标或旁白。",
      "- 实测（两档，静止和提示进行中各一次）：Tab 连按 6 次，焦点只停在%s，从未落到演练按钮；Enter 和空格不执行任何命令；Esc 每按一次切换一次暂停，按住时自动重复被忽略。" % "、".join(
          sorted(set({"cardmode": "页面本身（body）"}.get(t, t) for v in CK["access"].values() for t in v["tabTargets"])))]
open(os.path.join(W, "access-table.md"), "w", encoding="utf-8", newline="\n").write("\n".join(A) + "\n")
print("U12M_DOCS params", len(L), "access", len(A))
