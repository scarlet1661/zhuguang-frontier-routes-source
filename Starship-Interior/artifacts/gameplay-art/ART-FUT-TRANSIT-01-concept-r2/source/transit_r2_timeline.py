# ART-FUT-TRANSIT-01 r2 (Claude, MAIN-182 item 2 / 4, MAIN-183): time curves and the four presentation classes on example timelines, the
# necessary local transition frames (text-free thumbnails of the effect layer), and the text-free effect layers themselves (layers/*.png,
# additive on black, standard tier, 1280 x 720). Durations of phases are runtime data (PhaseDurationSeconds); the example timelines use the
# prototype values only to draw the axis. CPU concept - no frame here proves a flash rate or a fade time on a GPU.
# Usage: python transit_r2_timeline.py <out dir> <font ttf>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import transit_r2_fx as FX
OUT, FONT = sys.argv[1:3]; F = lambda s: ImageFont.truetype(FONT, s)
for d in ("boards", "layers", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
CLS = {"none": ((150, 150, 150), "无特效"), "frozen": ((90, 130, 220), "冻结"), "continuous": ((40, 160, 120), "持续"), "oneshot": ((230, 140, 40), "一次性")}
# ---------------------------------------------------------------- example timelines: (start s, end s, class, label, intensity f(t_local) or None)
def cont(fn, key, t0, dur): return lambda t: fn(np.clip((t - t0) / dur, 0, 1))[key]
SC = {
 "A 正常量子航程（含菜单暂停）": [(0, 6, "none", "orbital_depart", None), (6, 14, "continuous", "charge p 0→1", cont(FX.charge, "ring", 6, 8)), (14, 30, "continuous", "cruise", lambda t: FX.cruise(min((t - 14) / 60, 1))["streak"]),
     (14, 14.8, "oneshot", "CruiseStarted 0.8 s", None), (30, 36, "frozen", "菜单暂停：p 不变", lambda t: FX.cruise(16 / 60)["streak"]), (36, 50, "continuous", "cruise 续", lambda t: FX.cruise(min((t - 20) / 60, 1))["streak"]),
     (50, 54, "continuous", "exit p 0→1", cont(FX.exitc, "streak", 50, 4)), (54, 55, "oneshot", "ExitCompleted 1 s", lambda t: FX.cue_exit_completed(t - 54)["ring"] / .6), (55, 62, "none", "orbital_arrive → 原进近", None)],
 "B 读档进巡航、手动打断、按 C 回航路": [(0, 10, "continuous", "读档：cruise 从 p = 0.4 直接开始（不重播充能）", lambda t: 1.0), (10, 10.5, "oneshot", "Interrupted 0.5 s（真实制动）", lambda t: FX.cue_interrupted(t - 10)["edge"] / .35),
     (10.5, 22, "none", "manual（普通手动不再播）", None), (22, 30, "none", "C · 有偏移 → rejoin", None), (30, 44, "continuous", "cruise 静默恢复（无 CruiseStarted）", lambda t: 1.0)],
 "C 保存失败与离座": [(0, 8, "continuous", "cruise", lambda t: 1.0), (8, 8.15, "none", "", lambda t: 1 - (t - 8) / .15), (8.15, 18, "none", "save_failed：0.15 s 清零 → 保存暂停（原保存错误 HUD）", None),
     (18, 26, "continuous", "重试成功：cruise 静默续接", lambda t: 1.0), (26, 36, "none", "离座：interior_view，舱内不叠加（导航继续）", None), (36, 46, "continuous", "回座：持续层按 p 直接显示", lambda t: 1.0)]}
W_, rowH = 1720, 132; im = Image.new("RGB", (W_, 120 + len(SC) * rowH + 500), (246, 246, 242)); d = ImageDraw.Draw(im)   # (first draw: 1500 px cut the notes)
d.text((12, 10), "TRANSIT-01 r2 · 四类表现在时间轴上的样子（示例时长为原型值，实际时长全部取运行时 PhaseDurationSeconds；CPU 概念，不证明 GPU 渐隐 / 频率）", font=F(16), fill=(20, 30, 34))
for i, (k, (c, t)) in enumerate(CLS.items()): d.rectangle((12 + i * 150, 44, 32 + i * 150, 60), fill=c); d.text((38 + i * 150, 42), t, font=F(14), fill=(20, 30, 34))
for r, (title, segs) in enumerate(SC.items()):
    y0 = 84 + r * rowH; tmax = max(s[1] for s in segs); X = lambda t: 60 + t / tmax * (W_ - 90); d.text((12, y0), title, font=F(15), fill=(20, 30, 34))
    d.line((X(0), y0 + 100, X(tmax), y0 + 100), fill=(120, 120, 120))
    for t0, t1, cl, lab, fn in segs:
        yb = y0 + (24 if cl != "oneshot" else 74); d.rectangle((X(t0), yb, max(X(t1), X(t0) + 3), yb + 16), fill=CLS[cl][0]); d.text((X(t0) + 3, yb + (18 if cl != "oneshot" else -16)), lab, font=F(11), fill=(30, 40, 44))
        if fn is not None:
            ts = np.linspace(t0, t1, 60); d.line([(X(t), y0 + 100 - 30 * float(fn(t))) for t in ts], fill=CLS[cl][0], width=2)
    for t in range(0, int(tmax) + 1, 5): d.text((X(t) - 6, y0 + 104), "%d s" % t, font=F(10), fill=(100, 100, 100))
# ---------------------------------------------------------------- curves
cy0 = 84 + len(SC) * rowH + 10; d.text((12, cy0), "参数曲线（候选）：左 = 持续层，自变量 PhaseProgress p；右 = 一次性，自变量 τ = 收到提示后的秒数", font=F(15), fill=(20, 30, 34))
def plot(x0, y0, w, h, xs, series, xlab):
    d.rectangle((x0, y0, x0 + w, y0 + h), outline=(160, 160, 160))
    for lab, col, ys in series: d.line([(x0 + (xv - xs[0]) / (xs[-1] - xs[0]) * w, y0 + h - yv * h) for xv, yv in zip(xs, ys)], fill=col, width=2)
    for j, (lab, col, _) in enumerate(series): d.line((x0, y0 + h + 30 + j * 17, x0 + 22, y0 + h + 30 + j * 17), fill=col, width=3); d.text((x0 + 28, y0 + h + 22 + j * 17), lab, font=F(12), fill=col)   # legend under the plot
    d.text((x0 + w - 70, y0 + h + 2), xlab, font=F(11), fill=(90, 90, 90))
p = np.linspace(0, 1, 101); tau = np.linspace(0, 1.2, 121)
plot(12, cy0 + 30, 470, 300, p, [("充能环强度", (40, 120, 170), [FX.charge(v)["ring"] for v in p]), ("充能环半径 (1.28–1.50 → 归一)", (120, 60, 150), [(FX.charge(v)["radius"] - 1.28) / .22 for v in p]),
                                 ("巡航星流强度", (40, 160, 120), [FX.cruise(v)["streak"] for v in p]), ("退出星流强度", (200, 90, 40), [FX.exitc(v)["streak"] for v in p]), ("退出星流长度 / 0.55", (150, 120, 30), [FX.exitc(v)["length"] / .55 for v in p])], "p 0 → 1")
plot(510, cy0 + 30, 470, 300, tau, [("ExitCompleted 外扩环 / 0.6", (40, 120, 170), [FX.cue_exit_completed(v)["ring"] / .6 for v in tau]), ("Interrupted 琥珀边缘 / 0.35", (230, 140, 40), [FX.cue_interrupted(v)["edge"] / .35 for v in tau]),
                                    ("Interrupted 断裂星流 / 0.55", (200, 90, 40), [FX.cue_interrupted(v)["streak"] / .55 for v in tau]), ("CruiseStarted 长度增益 − 1 / 0.3", (40, 160, 120), [(FX.cue_cruise_started(v)["lengthBoost"] - 1) / .3 for v in tau])], "τ 0 → 1.2 s")
notes = ["· 持续层只看 (Phase, p)：读档、换视角、回座、按 C 恢复都直接画出当前 p，不重播入场", "· Animate = false（菜单 / 面板 / 报告）：p 冻结，画面停住；正在播的一次性提示清除",
         "· 一次性只认 MAIN-183 的 Cue（ChargeStarted / ExitStarted 无单独画面）", "  Phase = manual 本身从不触发中断画面", "· save_failed / read_only / invalid：0.15 s 线性清零，不播退出或中断画面", "· interior_view：舱内立即关闭；导航不受影响",
         "· 全部不闪：每条曲线单调起落，不来回；≤ 3 次 / 秒只是上限，不代表观感已验"]
for j, n in enumerate(notes): d.text((1000, cy0 + 34 + j * 26), n, font=F(12), fill=(30, 40, 44))
im.save(os.path.join(OUT, "boards", "TRANSIT-01-r2-timeline.png"))
# ---------------------------------------------------------------- local transition frames + text-free layers
fr = FX.Frame(1280, 720); STR = [("charge", .1, None, 0), ("charge", .5, None, 0), ("charge", .9, None, 0), ("cruise", .5, "CruiseStarted", .2), ("cruise", .5, None, 0), ("exit", .3, None, 0), ("exit", .8, None, 0),
                               (None, 0, "ExitCompleted", .2), (None, 0, "ExitCompleted", .6), ("cruise", .5, None, 0), (None, 0, "Interrupted", .1), (None, 0, "Interrupted", .3)]
LAB = ["charge p 0.1", "charge p 0.5", "charge p 0.9", "cruise + CruiseStarted τ 0.2", "cruise p 0.5", "exit p 0.3", "exit p 0.8", "ExitCompleted τ 0.2", "ExitCompleted τ 0.6", "cruise（打断前）", "Interrupted τ 0.1", "Interrupted τ 0.3"]
tw, th = 300, 169; strip = Image.new("RGB", (6 * (tw + 8) + 16, 2 * (th + 30) + 70), (246, 246, 242)); ds = ImageDraw.Draw(strip)
ds.text((12, 10), "必要局部过渡帧（效果层本身，无文字、黑底相加；标准档；上行 = 正常航程，下行末三格 = 真实打断）", font=F(15), fill=(20, 30, 34)); layers = {}
for i, ((ph, pv, cue, tv), lab) in enumerate(zip(STR, LAB)):
    lay = fr.layer(ph, pv, cue, tv, "standard"); x, y = 12 + (i % 6) * (tw + 8), 44 + (i // 6) * (th + 30)
    strip.paste(Image.fromarray(FX.enc(lay)).resize((tw, th), Image.LANCZOS), (x, y)); ds.text((x, y + th + 4), lab, font=F(12), fill=(20, 30, 34))
    fn = "%s_%s.png" % (ph or "cue", ("p%03d" % int(pv * 100)) if cue is None else "%s_t%03d" % (cue, int(tv * 100)))
    Image.fromarray(FX.enc(lay)).save(os.path.join(OUT, "layers", fn)); layers[fn] = {"phase": ph, "p": pv, "cue": cue, "tau": tv, "tier": "standard", "blend": "add in scene-linear, outside the HUD / interior masks only"}
strip.save(os.path.join(OUT, "boards", "TRANSIT-01-r2-transition-frames.png"))
json.dump({"curves": FX.CURVES, "presets": FX.PRESETS, "layers": layers, "examples": {k: [{"t0": a, "t1": b, "class": c, "label": l} for a, b, c, l, _ in v] for k, v in SC.items()}},
          open(os.path.join(OUT, "data", "time-curves.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("TIMELINE_OK", len(layers))
