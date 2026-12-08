# ART-FUT-TRANSIT-01 r2 (Claude, MAIN-182 items 2 / 3 / 4, MAIN-183): the nine transition cases of the MAIN-182 contract mapped onto the
# MAIN-183 snapshot fields and the four presentation classes (none / frozen / continuous / one-shot), the phase -> class table, the J1 / J2
# split of WORLD target versus SCREEN decoration, and the corrected machine files: frames-r2.json (stage-6 runtimePhase null everywhere,
# J5 reusesPresentation = nav_approach; Q5 driven by Cue Interrupted, not by Phase manual) and effect-spec-r2.json (measurement definition,
# tiers, curves). Claude documents the mapping only - Epoch / Sequence / FCursor and every runtime decision stay Codex's.
# Usage: python transit_r2_states.py <r1 staging> <time-curves json> <hud json> <out dir> <font ttf>
import sys, os, json, re
from PIL import Image, ImageDraw, ImageFont
R1, TCJ, HUDJ, OUT, FONT = sys.argv[1:6]; F = lambda s: ImageFont.truetype(FONT, s)
for d in ("boards", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
CLS = {"none": ((150, 150, 150), "无特效"), "frozen": ((90, 130, 220), "冻结"), "continuous": ((40, 160, 120), "持续"), "oneshot": ((230, 140, 40), "一次性")}
CASES = [
 {"case": "initial load in cruise", "zh": "读档时正处于巡航", "snapshot": "Phase cruise · ShowQuantum · Animate · Cue None（首次绑定静默）", "class": ["continuous"],
  "picture": "按权威 PhaseProgress 直接画巡航", "never": "不补播充能、CruiseStarted、退出或中断"},
 {"case": "cruise to manual by actual user brake", "zh": "巡航中玩家真实制动 / 操纵", "snapshot": "Cue Interrupted（动画中的量子阶段 → manual 的实时边沿）→ Phase manual", "class": ["oneshot", "none"],
  "picture": "一次琥珀边缘 + 断裂星流，0.5 s 内淡完；随后无特效，船位保持权威值", "never": "不闪、不重复；不当作退出"},
 {"case": "manual without previous quantum phase", "zh": "普通手动航行（之前没有量子阶段）", "snapshot": "Phase manual · Control manual · Cue None", "class": ["none"],
  "picture": "无量子画面", "never": "不能因 Phase = manual 播中断（“manual 不是爆闪触发器”）"},
 {"case": "C with zero offset", "zh": "按 C 接管且零偏移", "snapshot": "Phase 直接回原量子阶段 · Cue None（静默）", "class": ["continuous"],
  "picture": "持续层按当前 p 直接续上", "never": "不经 rejoin、不补播阶段入场"},
 {"case": "C with nonzero offset", "zh": "按 C 接管且有偏移", "snapshot": "Phase rejoin（中性）→ 原阶段；Cue None", "class": ["none", "continuous"],
  "picture": "rejoin 期间无特效；回到航路后持续层静默续上", "never": "不补播 ChargeStarted / CruiseStarted"},
 {"case": "save failed or source invalid", "zh": "保存失败 / 只读 / 来源无效", "snapshot": "BlockReason save_failed | read_only | invalid_source · ShowQuantum false", "class": ["none"],
  "picture": "效果 0.15 s 线性清零；保留原保存错误 HUD", "never": "不能装成正常退出或量子中断"},
 {"case": "menu pause then continue", "zh": "菜单 / 面板 / 报告暂停后继续", "snapshot": "Suspended · Animate false · ShowQuantum 仍为 true · AllowCues false", "class": ["frozen", "continuous"],
  "picture": "暂停期间停在当前 p；继续后从同一 p 续播；在途的一次性提示清除", "never": "同一快照不产生新的过渡"},
 {"case": "leave pilot during auto navigation", "zh": "自动导航中离开驾驶位", "snapshot": "View interior · BlockReason interior_view · ShowQuantum false", "class": ["none"],
  "picture": "舱内不叠加任何屏幕效果；导航照常；回座后持续层按 p 直接显示", "never": "不染舱内、仪表或文字"},
 {"case": "exit to approach", "zh": "退出 → 目的地进近", "snapshot": "Cue ExitCompleted（exit → orbital_arrive 的实时边沿）", "class": ["oneshot", "none"],
  "picture": "一道柔和外扩环，1 s 一次；随后中性进近，由原降落 / 停靠流程收尾", "never": "不重复、不在读档时补播"}]
PHASES = [("inactive", "none", "无航程"), ("invalid", "none", "读档失败 / 来源无效：清零"), ("orbital_depart", "none", "常规空间"), ("charge", "continuous", "充能环随 p 收拢"),
          ("cruise", "continuous", "径向星流"), ("exit", "continuous", "星流随 p 缩短"), ("orbital_arrive", "none", "原进近"), ("local_approach_ready", "none", "原停靠流程"),
          ("manual", "none", "中断画面只来自 Cue"), ("rejoin", "none", "中性回航路")]
W_ = 1760; rh = 58; H_ = 130 + len(CASES) * rh + 60 + 2 * 46 + 300; im = Image.new("RGB", (W_, H_), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((12, 10), "TRANSIT-01 r2 · 9 类恢复 / 接管 / 暂停 / 保存保护情况（MAIN-182 契约）→ MAIN-183 快照字段 → 四类表现", font=F(19), fill=(20, 30, 34))
d.text((12, 40), "Claude 只给状态图与说明；Epoch / Sequence / FCursor、事件判定与时间全部由 Codex 运行时负责，美术不保存事件、不控制船位或时间", font=F(13), fill=(90, 98, 106))
for i, (k, (c, t)) in enumerate(CLS.items()): d.rectangle((1180 + i * 140, 40, 1198 + i * 140, 56), fill=c); d.text((1204 + i * 140, 38), t, font=F(13), fill=(20, 30, 34))
cols = [(12, "#"), (40, "情况"), (300, "快照（MAIN-183 字段）"), (820, "类别"), (960, "画面"), (1380, "不许发生")]; y = 70
for x, t in cols: d.text((x, y), t, font=F(14), fill=(20, 30, 34))
for i, c in enumerate(CASES):
    y = 96 + i * rh; d.rectangle((10, y - 4, W_ - 10, y + rh - 8), outline=(210, 210, 206)); d.text((14, y + 8), str(i + 1), font=F(14), fill=(20, 30, 34))
    d.text((40, y), c["zh"], font=F(14), fill=(20, 30, 34)); d.text((40, y + 22), c["case"], font=F(11), fill=(110, 116, 122))
    def wrap(t, maxw):                                                                         # by pixel width, never splitting a Latin word / key
        out, cur = [], ""
        for tok in re.findall(r"[A-Za-z0-9_./|=+]+|\s+|.", t):
            if F(12).getlength(cur + tok) > maxw and cur.strip(): out.append(cur.rstrip()); cur = tok.lstrip()
            else: cur += tok
        return out + [cur] if cur else out
    for j, ln in enumerate(wrap(c["snapshot"], 505)[:2]): d.text((300, y + j * 20), ln, font=F(12), fill=(30, 40, 44))
    for j, cl in enumerate(c["class"]): d.rectangle((820 + j * 66, y + 6, 880 + j * 66, y + 28), fill=CLS[cl][0]); d.text((826 + j * 66, y + 8), CLS[cl][1], font=F(12), fill=(255, 255, 255))
    for j, ln in enumerate(wrap(c["picture"], 400)[:2]): d.text((960, y + j * 20), ln, font=F(12), fill=(30, 40, 44))
    for j, ln in enumerate(wrap(c["never"], 360)[:2]): d.text((1380, y + j * 20), ln, font=F(12), fill=(170, 60, 40))
y = 96 + len(CASES) * rh + 14; d.text((12, y), "相位默认类别（健康来源、驾驶座或外部视角、未暂停时）：", font=F(15), fill=(20, 30, 34))
for i, (ph, cl, note) in enumerate(PHASES):
    x = 12 + (i % 5) * 348; yy = y + 30 + (i // 5) * 46; d.rectangle((x, yy, x + 18, yy + 18), fill=CLS[cl][0]); d.text((x + 26, yy - 2), ph, font=F(14), fill=(20, 30, 34)); d.text((x + 26, yy + 18), note, font=F(11), fill=(90, 98, 106))
# ---------------------------------------------------------------- J1 / J2: world target vs screen decoration (stage 6 candidate)
y = y + 30 + 2 * 46 + 10; d.text((12, y), "阶段 6（候选，未实现）· J1 / J2 中央入口：拆成世界目标与屏幕装饰两层", font=F(15), fill=(20, 30, 34))
for k, (fn, lab) in enumerate((("J1_lane_approach", "J1 r1 画面（原样引用）"), ("J2_window_align", "J2 r1 画面（原样引用）"))):
    t = Image.open(os.path.join(R1, "frames", fn + ".png")).resize((320, 180), Image.LANCZOS); im.paste(t, (12 + k * 336, y + 30)); d.text((12 + k * 336, y + 214), lab, font=F(12), fill=(20, 30, 34))
rules = ["· 世界目标：入口褶皱和信标是世界空间里的真实目标，按实际位置渲染，可以出现在画面中央；要求：目的地标记始终可读——", "  标记周围 1.5 倍标记半径内的附加亮度 ΔL ≤ 0.02，并保留描边对比度",
         "· 屏幕装饰：跃迁的纵深折叠带属于屏幕装饰，同样不得进入中央安全区，同样受 HUD / 座舱遮罩约束", "· 运行时：阶段 6 所有 runtimePhase 一律为 null；J5 只标 reusesPresentation = nav_approach，不写任何未来接口",
         "· 中央入口光圈只是未批准的候选，不作为当前需求"]
for j, r_ in enumerate(rules): d.text((700, y + 34 + j * 26), r_, font=F(13), fill=(30, 40, 44))
im.crop((0, 0, W_, y + 244)).save(os.path.join(OUT, "boards", "TRANSIT-01-r2-state-cases.png"))
json.dump({"source": "MAIN-182 presentation-contract.json transitionCases (9) + MAIN-183 presentation-contract.json fields", "classes": {k: v[1] for k, v in CLS.items()}, "cases": CASES,
           "phaseDefaultClass": [{"phase": p, "class": c, "note": n} for p, c, n in PHASES],
           "ownership": "Codex: Epoch / Sequence / FCursor, cue decisions, timing, masks from actual Slate / DPI; Claude: this mapping and the concept pictures only; nothing persisted, no ship position or time control"},
          open(os.path.join(OUT, "data", "state-cases.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- corrected machine files
FR = json.load(open(os.path.join(R1, "frames.json"), encoding="utf-8")); out = []
for f in FR:
    g = dict(f, file="r1:" + f["file"])
    if f["file"].endswith("Q5_interrupt.png"): g["runtimePhase"] = None; g["trigger"] = {"cue": "Interrupted", "phaseAfter": "manual"}; g["note"] = "driven by the MAIN-183 Cue Interrupted only; Phase manual alone never plays it"
    if f["kind"] == "jump": g["runtimePhase"] = None
    if f["file"].endswith("J5_local_approach.png"): g["reusesPresentation"] = "nav_approach"; g["note"] = "stage 6 has no runtime binding; the in-system approach picture / icon could be reused - not a runtime key"
    out.append(g)
json.dump({"supersedes": "ART-FUT-TRANSIT-01-concept/staging/frames.json (r1 kept byte-identical)", "phase6RuntimeBinding": None, "frames": out}, open(os.path.join(OUT, "data", "frames-r2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
TC = json.load(open(TCJ, encoding="utf-8")); HUD = json.load(open(HUDJ, encoding="utf-8"))
SPEC = {"supersedes": "ART-FUT-TRANSIT-01-concept/staging/effect-spec.json (r1 kept); r1's addLuminanceMax / gains were PAINTING gains of the concept frames, not measured luminance",
        "status": "concept parameters - no effect asset, no material, no runtime change; not GPU-measured",
        "measurement": {"quantity": "display-referred relative luminance L (WCAG): decode the final sRGB frame, L = 0.2126 R + 0.7152 G + 0.0722 B",
                        "deltaL": "per pixel L(effect on) - L(effect off) on the SAME frame with exposure locked (manual / fixed EV during transit; auto-exposure must not read the effect layer)",
                        "regions": {"permitted": "viewport minus HUD widgets (+ margin / feather) minus cockpit interior or ship occluder", "hudWidgets": "the arranged Slate rectangles themselves - must be 0",
                                    "interior": "cockpit interior / instruments / text - must be 0", "centreEllipse": "screen decorations must be 0; world targets exempt but keep the destination marker readable"},
                        "statistics": ["mean of deltaL over the permitted region", "95th percentile of deltaL over the permitted region", "time series of the mean at >= 60 Hz for flash / rate checks"],
                        "flashDefinition": "WCAG 2.3.1 general flash: a pair of opposing changes of >= 0.1 in L where the darker state is < 0.8, over a combined area >= 25 % of the screen; target: none at all",
                        "candidateTargets": {"cruiseMean": 0.035, "cruiseP95": 0.25, "chargeMean": 0.02, "exitCompletedPeakMean": 0.04, "interruptedPeakMean": 0.03, "rateOfMeanPer0_5s": 0.05},
                        "conceptEstimates": {k: v["cruiseP05"]["tiersPermittedArea"] for k, v in HUD["layouts"].items()},
                        "note": "conceptEstimates are CPU estimates on the historical MAIN173 captures; the r1 tier exceeds the candidate targets, the standard tier meets them; GPU measurement by Codex decides"},
        "layers": {"base": "the game frame (no effect)", "effect": "additive, scene-linear, text-free (layers/*.png show it on black)", "mask": "HUD + interior / occluder, from actual Slate rectangles at actual DPI every frame (masks/*_ref.png are reference only)",
                   "worldTarget": "stage-6 lane entrance and beacons are world objects, not screen decorations"},
        "presets": TC["presets"], "presetNote": "r1 = concept frames (too bright by the metric); standard = proposed default; low / off = comfort options; no runtime option exists yet",
        "curves": TC["curves"], "quantumColourLinear": [.55, .85, 1.0], "interruptColourLinear": [1.0, .55, .15],
        "runtime": {"source": "MAIN-183 FWayfarerGameplay::TransitPresentation() -> FSnapshot; FCursor::Poll -> ECue", "continuousDriver": "Phase + PhaseProgress (from PhaseSeconds / PhaseDurationSeconds)",
                    "oneShotDriver": "Cue (ChargeStarted / CruiseStarted / ExitStarted / Interrupted / ExitCompleted) with AllowCues", "permission": "ShowQuantum is permission, not a screen-wide instruction; Animate false = freeze"},
        "laneJump": {"status": "stage 6 candidate - not implemented", "runtimePhase": None, "runtimeKeys": None, "colourLinear": {"amber": [1.0, .62, .25], "violet": [.55, .35, 1.0]},
                     "rule": "the warm longitudinal fold stays distinct from the cold radial quantum streaks; entrance / beacons are world targets; position / 4U / power not frozen"}}
json.dump(SPEC, open(os.path.join(OUT, "data", "effect-spec-r2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("STATES_OK", len(CASES))
