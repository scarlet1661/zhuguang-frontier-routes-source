# ART-FUT-TRANSIT-01 (Claude): concept storyboards that keep the two kinds of travel visually apart (ArtRequests "8 / ART-FUT-TRANSIT-01",
# concept-ready). Design previews drawn on the CPU (numpy + PIL) - not Unreal frames, not effect assets.
#   in-system quantum (implemented; WFTransit::Phase keys orbital_depart / charge / cruise / exit / orbital_arrive, an interrupt is phase
#     manual and C resumes through rejoin): COOL cyan-white, RADIAL
#     streaks on the periphery, a single soft ring at exit
#   cross-system lane jump (stage 6 candidate, not implemented): WARM amber + violet, a slow LONGITUDINAL fold tunnel, the entrance marked
#     by beacon buoys and a navigation anchor station
# Shared rules drawn into every frame: the central safe ellipse stays clear of effect particles, the HUD band is never covered, no element
# flashes (<= 3 Hz), phase names / timers / distances are runtime text (shown here as grey placeholders, never baked).
# Usage: python transit_frames.py <out dir> <font ttf>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT, FONT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, "frames"), exist_ok=True); F = lambda s: ImageFont.truetype(FONT, s)
W, H = 1280, 720; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); CX, CY = W / 2, H * .46
RX, RY = .30 * W, .28 * H                                                                         # central safe ellipse semi-axes
SAFE = ((X - CX) / RX) ** 2 + ((Y - CY) / RY) ** 2                                                # < 1 inside
PERI = np.clip((np.sqrt(SAFE) - 1.0) / .35, 0, 1)                                                  # 0 in the safe zone -> 1 on the periphery
QCOL = np.array([.55, .85, 1.0], np.float32); JA = np.array([1.0, .62, .25], np.float32); JV = np.array([.55, .35, 1.0], np.float32)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)
def stars(seed, n=1400, tint=(1, 1, 1), warm=0.0):
    rng = np.random.default_rng(seed); img = np.zeros((H, W, 3), np.float32); xs, ys = rng.random(n) * W, rng.random(n) * H; b = rng.pareto(2.2, n) * .05 + .02
    for x, y, v in zip(xs, ys, b):
        xi, yi = int(x), int(y); t = rng.random(); col = np.array(tint) * (1 - warm * t) + np.array([1.0, .8, .6]) * warm * t
        img[yi, xi] += col * min(v, 1.2)
        if v > .25:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= yi + dy < H and 0 <= xi + dx < W: img[yi + dy, xi + dx] += col * v * .3
    return img
def body(img, cx, cy, r, col, light=(-.6, -.4), rim=(.35, .5, .7), bands=0.0, seed=1):
    d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2); m = d < r; nx, ny = (X - cx) / r, (Y - cy) / r; nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lam = np.clip(-(nx * light[0] + ny * light[1]) * .8 + nz * .45, 0, 1); tex = 1 + bands * np.sin(ny * 9 + np.sin(nx * 4 + seed) * 1.5)
    img[m] = (np.array(col) * (lam * tex)[..., None] + np.array(rim) * (np.clip(1 - nz, 0, 1) ** 4 * .35)[..., None])[m]
    halo = np.exp(-np.clip(d - r, 0, None) / (r * .04)) * (d >= r); img += np.array(rim) * .15 * halo[..., None]; return img
def streaks(img, seed, n, length, col, broken=False, gain=1.0):
    rng = np.random.default_rng(seed); ang = rng.random(n) * 2 * math.pi; r0 = (rng.random(n) ** .6) * .75 + .32
    lay = Image.new("F", (W, H), 0); d = ImageDraw.Draw(lay)
    for a, r in zip(ang, r0):
        ca, sa = math.cos(a), math.sin(a); r1 = r * (1 + length * (.6 + .8 * rng.random()))
        segs = [(r, r1)] if not broken else [(r + k * (r1 - r) / 5, r + (k + .55) * (r1 - r) / 5) for k in range(0, 5, 2)]
        for s0, s1 in segs: d.line([(CX + ca * s0 * RX * 1.6, CY + sa * s0 * RY * 1.6), (CX + ca * s1 * RX * 1.6, CY + sa * s1 * RY * 1.6)], fill=float(.25 + .5 * rng.random()), width=1 + int(rng.random() * 1.6))
    a = np.asarray(lay, np.float32) * PERI * gain; img += a[..., None] * col; return img
def ring(img, rad, width, col, gain):
    d = np.sqrt(((X - CX) / (RX * 1.6)) ** 2 + ((Y - CY) / (RY * 1.6)) ** 2); g = np.exp(-((d - rad) / width) ** 2) * gain * np.clip(PERI * 1.5, 0, 1); img += g[..., None] * col; return img
def tunnel(img, phase, gain):
    ang = np.arctan2(Y - CY, X - CX); dd = np.sqrt(((X - CX) / (RX * 1.6)) ** 2 + ((Y - CY) / (RY * 1.6)) ** 2) + 1e-3
    depth = 1.0 / dd; band = .5 + .5 * np.sin(depth * 28.0 - phase + np.sin(ang * 3) * .8); fold = .5 + .5 * np.sin(ang * 7 + depth * 1.5)   # (first try: depth * 6 gave
    flow = .65 + .35 * np.sin(ang * 46 + depth * 4.0)                                              #  under one band across the periphery - read as a flat halo)
    t = (band ** 3 * flow)[..., None] * (JA * fold[..., None] + JV * (1 - fold)[..., None]) * (PERI ** 1.3)[..., None] * gain; img += t; return img
def vignette(img, col, gain):
    e = np.clip((np.sqrt(((X - CX) / (W * .55)) ** 2 + ((Y - CY) / (H * .55)) ** 2) - .75) / .4, 0, 1) ** 2; img += e[..., None] * np.array(col) * gain; return img
def beacons(d, pts, style, col):
    for x, y, s in pts:
        if style == "dash": d.ellipse((x - s, y - s, x + s, y + s), outline=col, width=2)
        else: d.ellipse((x - s, y - s, x + s, y + s), fill=col)
def anchor_station(d, x, y, s):
    c = (52, 58, 66); d.rectangle((x - 3 * s, y - 40 * s, x + 3 * s, y + 40 * s), fill=c)
    for k in (-30, -12, 8, 26): d.rectangle((x - 18 * s, y + k * s, x + 18 * s, y + (k + 4) * s), fill=c)
    d.ellipse((x - 26 * s, y - 50 * s, x - 6 * s, y - 34 * s), outline=c, width=max(1, int(2 * s))); d.ellipse((x + 8 * s, y + 30 * s, x + 30 * s, y + 52 * s), fill=c)
def cockpit(img):
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    d.polygon([(0, 0), (W, 0), (W, 34), (0, 34)], fill=255); d.polygon([(0, 0), (70, 0), (130, H * .80), (0, H * .80)], fill=255); d.polygon([(W, 0), (W - 70, 0), (W - 130, H * .80), (W, H * .80)], fill=255)
    d.polygon([(0, H * .78), (W, H * .78), (W, H), (0, H)], fill=255); d.polygon([(W * .30, H * .78), (W * .70, H * .78), (W * .64, H * .70), (W * .36, H * .70)], fill=255)
    a = np.asarray(m, np.float32)[..., None] / 255; return img * (1 - a) + np.array([.018, .02, .024]) * a
def finish(img, title, hud, spec, safe=False):
    im = Image.fromarray((srgb(img) * 255 + .5).astype(np.uint8)); d = ImageDraw.Draw(im)
    if safe:
        for k in range(0, 360, 6):
            a0, a1 = math.radians(k), math.radians(k + 3); d.line([(CX + RX * math.cos(a0), CY + RY * math.sin(a0)), (CX + RX * math.cos(a1), CY + RY * math.sin(a1))], fill=(120, 200, 120), width=2)
        d.text((CX - 70, CY - RY - 26), "中央安全区（无特效粒子）", font=F(16), fill=(120, 200, 120))
    d.rectangle((W * .36, H * .71, W * .64, H * .77), outline=(70, 80, 90), width=1); d.text((W * .37, H * .715), hud, font=F(18), fill=(150, 160, 170))
    d.text((W * .37, H * .80), "（状态 / 时长 / 距离均为运行时文字，示意灰字）", font=F(13), fill=(110, 118, 126))
    d.text((150, 44), title, font=F(22), fill=(230, 232, 235)); d.text((150, 74), spec, font=F(14), fill=(170, 176, 182))
    d.text((W - 380, H - 26), "示意座舱框，非 K-01 实际座舱；CPU 设计预览，非 Unreal 实机", font=F(12), fill=(110, 118, 126)); return im
FR = []
def save(name, im, meta): p = os.path.join(OUT, "frames", name + ".png"); im.save(p); FR.append(dict(meta, file="frames/%s.png" % name)); print("FRAME", name, flush=True)
# ---------------------------------------------------------------- in-system quantum (implemented phases)
base = stars(7)
f = body(base.copy(), 330, 560, 330, (.32, .36, .30), bands=.08); f = cockpit(f)
save("Q1_depart", finish(f, "Q1 驶离港区 / 轨道爬升（orbital_depart）", "驶离港区 / 轨道爬升", "常规空间：无量子特效；农业天体在左下"), {"kind": "quantum", "runtimePhase": "orbital_depart", "icon": "nav_assist"})
f = body(base.copy(), 330, 560, 330, (.32, .36, .30), bands=.08); f = ring(f, .80, .03, QCOL, .14); f = ring(f, .94, .025, QCOL, .09)   # (first try .30 / .18 crossed the view)
f = streaks(f, 11, 260, .06, QCOL, gain=.35); f = cockpit(f)
save("Q2_charge", finish(f, "Q2 量子驱动充能（charge，原型约 8 s）", "量子驱动充能  ▕████░░░░▏", "两道冷色环只在外围缓慢收拢；短粒子向中心汇聚；不闪烁、整屏亮度增量 ≤ 15 %"), {"kind": "quantum", "runtimePhase": "charge", "icon": "nav_q_charge"})
f = stars(8, 900); f = streaks(f, 12, 900, .55, QCOL, gain=1.0); f = ring(f, 1.15, .25, QCOL * .6, .10); f = cockpit(f)
im = finish(f, "Q3 量子航行（cruise，原型 30–90 s）", "量子航行  · 目的地 ◇", "径向星流只在外围；中央安全区不出粒子，目的地标记与 HUD 不被覆盖", safe=True)
ImageDraw.Draw(im).polygon([(CX, CY - 12), (CX + 12, CY), (CX, CY + 12), (CX - 12, CY)], outline=(200, 220, 235), width=2)
save("Q3_cruise", im, {"kind": "quantum", "runtimePhase": "cruise", "icon": "nav_q_cruise"})
f = stars(9); f = body(f, 900, 300, 120, (.42, .42, .44), light=(-.5, .2), rim=(.4, .45, .5), bands=.0, seed=3); f = streaks(f, 13, 400, .10, QCOL, gain=.40); f = ring(f, .55, .08, QCOL, .25); f = cockpit(f)
save("Q4_exit", finish(f, "Q4 退出量子航行（exit，原型约 4 s）", "退出量子航行", "星流迅速缩短；一道柔和外扩光环约 1 s 衰减，亮度增量 ≤ 25 %；目的地天体出现"), {"kind": "quantum", "runtimePhase": "exit", "icon": "nav_q_exit"})
f = stars(10); f = streaks(f, 14, 500, .30, QCOL, broken=True, gain=.55); f = vignette(f, (1.0, .55, .15), .35); f = cockpit(f)
save("Q5_interrupt", finish(f, "Q5 量子中断 → 手动航行（manual；按 C 经 rejoin 恢复）", "手动航行 · 速度（运行时）", "星流断裂；单次琥珀色边缘提示 0.5 s 渐隐（不重复闪烁）；船位保持在安全深空"), {"kind": "quantum", "runtimePhase": "manual", "icon": "nav_q_interrupted"})
# ---------------------------------------------------------------- cross-system lane jump (stage 6 candidate; not implemented)
bj = stars(21, 1300, warm=.25)
f = bj.copy(); fd = np.sqrt(((X - CX) / 150) ** 2 + ((Y - CY) / 95) ** 2); f += (np.exp(-((fd - 1) / .18) ** 2) * .35)[..., None] * JV; f = cockpit(f); im = finish(f, "J1 前往航道入口（阶段 6 候选）", "前往航道入口  · 距离（运行时）", "入口是测得的空间褶皱（淡紫椭圆），由信标浮标标出走廊；远处为导航锚站")
d = ImageDraw.Draw(im); pts = [(CX + sx * (150 + k * 70), CY + (k * 14 - 30) * (1 if sx > 0 else 1), 5 + k) for sx in (-1, 1) for k in range(4)]
beacons(d, pts, "dash", (235, 160, 70)); anchor_station(d, 1080, 250, 1.4); save("J1_lane_approach", im, {"kind": "jump", "runtimePhase": None, "candidate": "route to entrance", "icon": None})
f = bj.copy(); f += (np.exp(-((fd - 1) / .18) ** 2) * .45)[..., None] * JV; f = cockpit(f); im = finish(f, "J2 等待 / 对齐窗口（阶段 6 候选）", "航道窗口  ▕██████░░▏ 开启（运行时）", "窗口开启时信标由“虚线环”变为“实心点”：靠形状区分，不只换颜色")
d = ImageDraw.Draw(im); beacons(d, pts, "solid", (240, 235, 215)); anchor_station(d, 1080, 250, 1.4); save("J2_window_align", im, {"kind": "jump", "runtimePhase": None, "candidate": "wait / align window", "icon": None})
f = np.zeros((H, W, 3), np.float32) + .004; f = tunnel(f, 0.0, .55); f = cockpit(f)
save("J3_transit", finish(f, "J3 航道穿越（阶段 6 候选）", "航道穿越  · 预计（运行时）", "暖琥珀 + 紫色折叠隧道沿纵深缓慢流动（≤ 0.5 圈 / 秒），只在外围；与量子的径向冷色星流完全不同", safe=True),
     {"kind": "jump", "runtimePhase": None, "candidate": "transit", "icon": None})
f = stars(31, 1500, tint=(1.0, .9, .85), warm=.5); neb = np.exp(-((Y - X * .35 - 120) / 140) ** 2) * .10; f += neb[..., None] * np.array([.9, .45, .55]); f = ring(f, .9, .12, JA, .18); f = cockpit(f)
im = finish(f, "J4 出口确认（阶段 6 候选）", "出口确认 · 新星系资料时间（运行时）", "隧道向外打开；新星系星场色调不同（暖色星云带）；出口信标常亮"); beacons(ImageDraw.Draw(im), [(CX + 260, CY - 60, 7)], "solid", (240, 235, 215))
save("J4_exit_confirm", im, {"kind": "jump", "runtimePhase": None, "candidate": "exit confirmation", "icon": None})
f = stars(32, 1500, tint=(1.0, .9, .85), warm=.5); f += neb[..., None] * np.array([.9, .45, .55]); f = body(f, 980, 470, 210, (.40, .30, .24), light=(-.7, -.2), rim=(.6, .4, .3), bands=.12, seed=5); f = cockpit(f)
save("J5_local_approach", finish(f, "J5 本地进近（与星系内流程相同）", "目的地进近", "回到常规空间与原进近 / 停靠流程；只有安全确认抵达才更新所在星系"), {"kind": "jump", "runtimePhase": "orbital_arrive (existing)", "candidate": "local approach", "icon": "nav_approach"})
# ---------------------------------------------------------------- storyboard boards
def board(names, title, out):
    tw, th = 620, 349; cols = 3; rows = (len(names) + cols - 1) // cols; im = Image.new("RGB", (cols * (tw + 16) + 24, 96 + rows * (th + 16)), (24, 27, 31)); d = ImageDraw.Draw(im)
    d.text((16, 14), title, font=F(22), fill=(230, 232, 235)); d.text((16, 52), "CPU 设计预览（numpy / PIL 绘制），非 Unreal 实机、非特效资源；示意座舱框非 K-01 实际座舱", font=F(15), fill=(150, 158, 166))
    for i, n in enumerate(names):
        x, y = 16 + (i % cols) * (tw + 16), 88 + (i // cols) * (th + 16); im.paste(Image.open(os.path.join(OUT, "frames", n + ".png")).resize((tw, th), Image.LANCZOS), (x, y))
    im.save(os.path.join(OUT, out)); print("BOARD", out, flush=True)
board(["Q1_depart", "Q2_charge", "Q3_cruise", "Q4_exit", "Q5_interrupt"], "TRANSIT-01 · 星系内量子航行分镜（已实现的阶段：冷青白、径向、外围）", "TRANSIT-01-storyboard-quantum.png")
board(["J1_lane_approach", "J2_window_align", "J3_transit", "J4_exit_confirm", "J5_local_approach"], "TRANSIT-01 · 跨星系航道跃迁分镜（阶段 6 候选，未实现：暖琥珀 + 紫、纵深折叠、信标标定）", "TRANSIT-01-storyboard-jump.png")
json.dump(FR, open(os.path.join(OUT, "frames.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("FRAMES_OK", len(FR))
