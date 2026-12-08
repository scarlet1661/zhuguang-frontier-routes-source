# ART-FUT-TRANSIT-01 (Claude): state board + effect spec for the two kinds of travel. Quantum states are the IMPLEMENTED runtime phases
# (WayfarerStellarTransit.cpp WFTransit::Phase: orbital_depart / charge / cruise / exit / orbital_arrive / local_approach_ready; an interrupt
# is phase manual and C resumes through rejoin; HUD names from WayfarerGameplayStellar.cpp NavigationStatus), with the NAV-01 r1/r2 icon of
# each; lane-jump states are the 总体策划 9.3 flow (stage 6, NOT implemented, no runtime keys yet).
# Writes TRANSIT-01-states.png and effect-spec.json. Usage: python transit_states.py <NAV-01 r1 staging> <NAV-01 r2 staging> <frames dir> <out dir> <font ttf>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
N1, N2, FRD, OUT, FONT = sys.argv[1:6]; F = lambda s: ImageFont.truetype(FONT, s)
def icon(key):
    for root in (N2, N1):
        p = os.path.join(root, "icons", "64", key + ".png")
        if os.path.exists(p): return Image.open(p).convert("RGBA"), os.path.relpath(p, os.path.dirname(os.path.dirname(root))).replace("\\", "/")
    return None, None
Q = [("orbital_depart", "驶离港区 / 轨道爬升", "nav_assist", "Q1_depart", "常规空间，无特效"),
     ("charge", "量子驱动充能", "nav_q_charge", "Q2_charge", "外围冷色环收拢；原型约 8 s"),
     ("cruise", "量子航行", "nav_q_cruise", "Q3_cruise", "外围径向冷色星流；原型 30–90 s"),
     ("exit", "退出量子航行", "nav_q_exit", "Q4_exit", "星流收短 + 单次柔和外扩环；原型约 4 s"),
     ("orbital_arrive", "目的地进近", "nav_approach", None, "常规空间；原进近 / 停靠流程")]
QI = ("manual", "量子中断 → 手动航行", "nav_q_interrupted", "Q5_interrupt", "星流断裂 + 单次琥珀边缘提示 0.5 s")
J = [(None, "前往航道入口", None, "J1_lane_approach", "信标虚线环标出走廊；褶皱淡紫"), (None, "等待 / 对齐窗口", None, "J2_window_align", "窗口开启：信标虚线环 → 实心点"),
     (None, "航道穿越", None, "J3_transit", "外围暖琥珀 + 紫纵深折叠，≤ 0.5 圈 / 秒"), (None, "出口确认", None, "J4_exit_confirm", "隧道外开，新星场色调；出口信标常亮"),
     ("orbital_arrive（沿用）", "本地进近", "nav_approach", "J5_local_approach", "回到星系内流程")]
W, H = 1900, 1180; im = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(im)
d.text((20, 14), "TRANSIT-01 · 两类航行的状态与画面语言（概念；设计预览，非 Unreal 实机，非特效资源）", font=F(24), fill=(20, 30, 34))
d.text((20, 52), "上：星系内量子航行 = 已实现的运行时阶段（键名取自现有代码），图标沿用 NAV-01；下：跨星系航道跃迁 = 总体策划 9.3 流程，阶段 6 候选，尚无运行时键", font=F(15), fill=(70, 80, 84))
def lane(items, y, col, label, start_x=20):
    d.text((20, y - 34), label, font=F(19), fill=col); bw, gap = 330, 46; x = start_x
    for i, (key, name, ic, fr, cue) in enumerate(items):
        d.rectangle((x, y, x + bw, y + 300), outline=col, width=3); d.text((x + 10, y + 8), name, font=F(18), fill=(20, 30, 34))
        d.text((x + 10, y + 34), ("运行时键：" + key) if key else "运行时键：尚无（阶段 6）", font=F(13), fill=(90, 98, 106))
        if fr:
            t = Image.open(os.path.join(FRD, fr + ".png")).resize((bw - 20, 180), Image.LANCZOS); im.paste(t, (x + 10, y + 56))
        else: d.rectangle((x + 10, y + 56, x + bw - 10, y + 236), fill=(226, 228, 230)); d.text((x + 20, y + 130), "沿用原进近画面", font=F(15), fill=(90, 98, 106))
        if ic:
            ii, _ = icon(ic)
            if ii: bg = Image.new("RGBA", ii.size, (36, 40, 46, 255)); bg.alpha_composite(ii); im.paste(bg.convert("RGB"), (x + bw - 74, y + 6))
        d.text((x + 10, y + 244), cue, font=F(13), fill=(30, 40, 44)); d.text((x + 10, y + 268), ("图标：" + ic) if ic else "图标：待定（阶段 6）", font=F(12), fill=(90, 98, 106))
        if i < len(items) - 1: d.line((x + bw + 6, y + 150, x + bw + gap - 6, y + 150), fill=col, width=3); d.polygon([(x + bw + gap - 6, y + 150), (x + bw + gap - 16, y + 143), (x + bw + gap - 16, y + 157)], fill=col)
        x += bw + gap
    return x
QC, JC = (40, 120, 170), (190, 110, 30)
lane(Q, 120, QC, "星系内量子航行（已实现）：冷青白 · 径向 · 外围")
x = 20 + 2 * 376; d.line((x + 165, 420, x + 165, 452), fill=(200, 120, 40), width=3)   # interrupt branch under cruise
d.rectangle((x - 60, 452, x + 560, 538), outline=(200, 120, 40), width=3); d.text((x - 50, 458), "分支：" + QI[1] + "（运行时 manual；HUD“手动航行 / 手动待命”）", font=F(15), fill=(20, 30, 34))
d.text((x - 50, 484), QI[4] + "；图标 " + QI[2] + " → nav_manual", font=F(13), fill=(30, 40, 44)); d.text((x - 50, 508), "按 C 恢复：rejoin（HUD“导航接管 / 返回航路”，图标 nav_assist），回到航路后继续原阶段", font=F(13), fill=(30, 40, 44))
lane(J, 590, JC, "跨星系航道跃迁（阶段 6 候选，未实现）：暖琥珀 + 紫 · 纵深 · 信标标定")
RULES = ["共同约束（两类都适用）：", "· 中央安全椭圆（宽 60 %、高 56 %）内不出特效粒子；HUD 带与目的地标记永不被覆盖",
         "· 无闪烁：任何元素 ≤ 3 次 / 秒；整屏亮度 0.5 s 内变化 ≤ 20 %；退出 / 中断只用单次渐隐，不重复",
         "· 时长、进度、距离、窗口、资料时间全部来自运行时，不烘焙；原型 8 s / 30–90 s / 4 s 只用于分镜示意",
         "· 提供“减少动态效果”选项：特效降为 0，只保留图标 + 文字（NAV-01）",
         "· 两类航行用不同的色系、运动方向和设施：量子 = 冷色径向星流，无外部设施；跃迁 = 暖色纵深折叠 + 信标 / 标定塔 / 锚站"]
for i, r in enumerate(RULES): d.text((20, 935 + i * 26), r, font=F(16 if i else 18), fill=(20, 30, 34))
im = im.crop((0, 0, W, 935 + len(RULES) * 26 + 24)); im.save(os.path.join(OUT, "TRANSIT-01-states.png"))
SPEC = {"status": "concept parameters for Codex - no effect asset, no material, no runtime change",
        "global": {"safeEllipse": {"centre": [0.5, 0.46], "semiAxesOfScreen": [0.30, 0.28], "rule": "no effect particle / band inside; HUD band and destination marker never covered"},
                   "flash": "no element above 3 flashes per second; whole-frame luminance change <= 20 % within 0.5 s; exit / interrupt cues are single fades", "durations": "runtime-driven (charge / cruise / exit timers, window, ETA); never baked",
                   "reduceMotion": "option scales every effect to 0 and keeps icon + text (NAV-01)", "noTint": "effects never recolour the HUD or the cockpit interior lighting"},
        "quantum": {"colourLinear": [0.55, 0.85, 1.0], "motion": "radial streaks outward from the view centre (periphery only)",
                    "charge": {"rings": 2, "radiusOfSafe": [1.28, 1.50], "addLuminanceMax": 0.15, "behaviour": "rings contract slowly with the runtime charge progress; short particles converge"},
                    "cruise": {"streakCountHint": 900, "streakLengthHint": "0.3-1.0 x radius on the periphery", "addLuminanceMax": 0.35, "behaviour": "constant; destination marker unaffected"},
                    "exit": {"ring": "one soft ring expanding outward, decays ~1 s", "addLuminanceMax": 0.25, "behaviour": "streaks shorten to zero over the runtime exit time"},
                    "manual": {"meaning": "quantum interrupted by manual takeover (S.Running false)", "edgeColourLinear": [1.0, 0.55, 0.15], "edgeGainMax": 0.35, "duration": "single 0.5 s fade on entering manual from charge / cruise / exit only",
                               "behaviour": "streaks break into dashes and stop; ship stays at the safe deep-space position", "icons": ["nav_q_interrupted", "nav_manual"]},
                    "rejoin": {"meaning": "C resumes: navigation takes over and returns to the route", "effect": "none - normal space until the phase resumes", "icon": "nav_assist"},
                    "runtimeKeys": ["orbital_depart", "charge", "cruise", "exit", "orbital_arrive", "local_approach_ready", "manual", "rejoin"],
                    "runtimeSource": "WayfarerStellarTransit.cpp WFTransit::Phase + WayfarerQuantum.cpp WFQuantum::Phase; HUD names WayfarerGameplayStellar.cpp NavigationStatus"},
        "laneJump": {"status": "stage 6 candidate (总体策划 9.3) - not implemented, no runtime keys",
                     "colourLinear": {"amber": [1.0, 0.62, 0.25], "violet": [0.55, 0.35, 1.0]}, "motion": "longitudinal fold bands flowing along the view axis, <= 0.5 cycles / s, periphery only",
                     "entrance": "a measured spatial fold (faint violet ellipse), marked by beacon buoys (dashed ring = window closed, solid = open) and an entrance marker pylon; the navigation anchor station publishes data",
                     "exit": "tunnel opens outward; new-system star field tint; exit beacon steady", "states": ["route to entrance", "wait / align window", "transit", "exit confirmation", "local approach"]},
        "hardware": "see hardware.json - jump-core pod positions are candidates only (position, 4U, power not approved)"}
json.dump(SPEC, open(os.path.join(OUT, "effect-spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("STATES_OK")
