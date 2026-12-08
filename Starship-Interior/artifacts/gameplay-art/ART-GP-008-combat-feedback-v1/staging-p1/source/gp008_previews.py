# ART-GP-008-P1 (Claude): CPU preview sheets (PIL / numpy only, not an engine image).
#   GP008-<id>-contact.png : the 16-frame atlas (row-major from top-left) over checkerboard / black / grey, standard tier and low tier
#                            (low shown x2 nearest-neighbour); the tracer ribbon x4 / x8.  Straight-alpha "over" compositing, neutral, untinted.
#   GP008-scale-chart.png  : the five effects at their nominal cm sizes on the GP007-P2 side view (open proposal pose), additive, neutral;
#                            anchors = P1 markers (thrust_*, muzzle_* deployed) and two example impact points with +X = surface normal (+Z).
# Usage: python gp008_previews.py <out dir with textures/ effects.json scale/> <previews dir> <P1 markers.json> <font .ttc>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT, PV, MKJ, FONT = sys.argv[1:5]; os.makedirs(PV, exist_ok=True); E = json.load(open(os.path.join(OUT, "effects.json"), encoding="utf-8"))["effects"]
MK = json.load(open(MKJ, encoding="utf-8"))["markers"]
def F(s): return ImageFont.truetype(FONT, s)
INK, MID, BGS = (236, 236, 232), (170, 172, 176), (40, 42, 46)
def rgba(p): return np.asarray(Image.open(os.path.join(OUT, p)).convert("RGBA")).astype(float) / 255
def over(img, bg):
    a = img[..., 3:4]; return np.clip(img[..., :3] * a + bg * (1 - a), 0, 1)
def backgrounds(h, w):
    yy, xx = np.mgrid[0:h, 0:w]; chk = np.where(((yy // 16) + (xx // 16)) % 2 == 0, .60, .40)[..., None] * np.ones(3)
    return [("棋盘", chk), ("黑", np.zeros((h, w, 3))), ("灰", np.full((h, w, 3), .5))]
def U8(x): return Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8))
NAMES = {"muzzle": "炮口闪光 muzzle", "tracer": "短曳光 tracer", "metal_hit": "金属命中 metal_hit", "fault_spark": "设备故障火花 fault_spark", "thrust": "推进尾焰 thrust"}
for eid, e in E.items():
    std, low = rgba(e["files"]["standard"]), rgba(e["files"]["low"])
    if e["kind"] == "ribbon": std = np.kron(std, np.ones((4, 4, 1))); low = np.kron(low, np.ones((8, 8, 1))); tiers = (("标准档 %dx%d（x4 显示）" % tuple(e["size"]["standard"]), std), ("低档 %dx%d（x8 显示）" % tuple(e["size"]["low"]), low))
    else: low2 = np.kron(low, np.ones((2, 2, 1))); tiers = (("标准档 1024（16 帧，左上起逐行）", std), ("低档 512（x2 最近邻显示）", low2))
    h, w = tiers[0][1].shape[:2]; gap = 30; Wd = 40 + 3 * w + 2 * gap + 40; Hd = 120 + 2 * (h + 60) + 60
    S = Image.new("RGB", (Wd, Hd), BGS); d = ImageDraw.Draw(S)
    meta = "%s · %s · 名义 %d×%d cm · 轴心 (%.2f, %.2f) · +U = +X" % (NAMES[eid], "%d 帧 %.2f s %s" % (e["frames"], e["durationSeconds"], "循环" if e["loop"] else "单次") if e["kind"] != "ribbon" else "条带纹理",
                                                                  e["nominalLengthCm"], e["nominalWidthCm"], e["pivotNormalized"][0], e["pivotNormalized"][1])
    d.text((40, 24), "ART-GP-008-P1 " + meta, font=F(28), fill=INK)
    d.text((40, 66), "CPU 合成预览：直通 alpha 按 over 叠在三种背景上，中性未染色；不是 Unreal / GPU 画面", font=F(19), fill=MID)
    y = 110
    for title, img in tiers:
        d.text((40, y), title, font=F(20), fill=INK); y += 32
        for k, (bn, bg) in enumerate(backgrounds(*img.shape[:2])):
            x = 40 + k * (img.shape[1] + gap); S.paste(U8(over(img, bg)), (x, y)); d.text((x, y + img.shape[0] + 4), bn, font=F(16), fill=MID)
        y += img.shape[0] + 28
    S = S.crop((0, 0, Wd, y + 10)); S.save(os.path.join(PV, "GP008-%s-contact.png" % eid), optimize=True); print("SHEET", eid, S.size, flush=True)
# ---------------------------------------------------------------- combined scale chart
CAM = json.load(open(os.path.join(OUT, "scale", "scale-camera.json"))); base = np.asarray(Image.open(os.path.join(OUT, "scale", CAM["image"])).convert("RGBA")).astype(float) / 255
HB, WB = base.shape[:2]; s = CAM["pxPerCm"]; bgc = np.array([.06, .065, .08]); canvas = base[..., :3] * base[..., 3:4] + bgc * (1 - base[..., 3:4])
def px(xc, zc): return (WB / 2 + (xc - CAM["centreXCm"]) * s, HB / 2 - (zc - CAM["centreZCm"]) * s)
def cell(eid, k):
    e = E[eid]; img = rgba(e["files"]["standard"])
    if e["kind"] == "ribbon": return img
    c = e["columns"]; h = img.shape[0] // e["rows"]; return img[(k // c) * h:(k // c + 1) * h, (k % c) * h:(k % c + 1) * h]
def place(eid, k, anchor, direction):                               # direction: +X (right), -X (left) or +Z (up) on the side view
    global canvas
    e = E[eid]; im = cell(eid, k); L, Wd_ = e["nominalLengthCm"] * s, e["nominalWidthCm"] * s; pu, pv = e["pivotNormalized"]
    pil = Image.fromarray((im * 255 + .5).astype(np.uint8), "RGBA").resize((max(2, int(round(L))), max(2, int(round(Wd_)))), Image.BILINEAR)
    ax, ay = pu * pil.width, pv * pil.height
    if direction == "-X": pil = pil.transpose(Image.FLIP_LEFT_RIGHT); ax = pil.width - ax
    if direction == "+Z": pil = pil.transpose(Image.ROTATE_90); ax, ay = ay, pil.height - ax
    a = np.asarray(pil).astype(float) / 255; x0, y0 = int(round(anchor[0] - ax)), int(round(anchor[1] - ay))
    ys, xs = slice(max(0, y0), min(HB, y0 + a.shape[0])), slice(max(0, x0), min(WB, x0 + a.shape[1])); sub = a[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    canvas[ys, xs] = np.clip(canvas[ys, xs] + sub[..., :3] * sub[..., 3:4], 0, 1)                    # additive, neutral
P_ = {"thrust_main": MK["thrust_main"]["positionCm"], "thrust_r": MK["thrust_r"]["positionCm"], "muzzle_r": MK["muzzle_r"]["deployedCandidateCm"]}
place("thrust", 0, px(P_["thrust_main"][0], P_["thrust_main"][2]), "-X"); place("thrust", 5, px(P_["thrust_r"][0], P_["thrust_r"][2]), "-X")
place("muzzle", 3, px(P_["muzzle_r"][0], P_["muzzle_r"][2]), "+X")
hx = P_["muzzle_r"][0] + 650; place("tracer", 0, px(hx, P_["muzzle_r"][2]), "+X")
place("metal_hit", 4, px(-300, 4.1), "+Z"); place("fault_spark", 2, px(5, 63.6), "+Z")
TOP, BOT = 190, 170; S =Image.new("RGB", (WB + 80, HB + TOP + BOT), BGS); S.paste(U8(canvas), (40, TOP)); d = ImageDraw.Draw(S)
d.text((40, 24), "ART-GP-008-P1 · 组合尺度图：五类效果按名义尺寸放在 GP007-P2 侧视（开启提案姿态）上", font=F(30), fill=INK)
d.text((40, 70), "Cycles CPU 侧视底图 + PIL 加法合成，中性未染色、同一比例 %.2f px/cm；锚点 = P1 markers（推力取排气方向 −X，炮口取展开候选位置）及两个示例受击点（+X = 表面法线 +Z）；非实机" % s, font=F(19), fill=MID)
d.text((40, 100), "只示意尺度和方向：颜色 / 强度 / 触发时机 / 次数都由运行时决定", font=F(19), fill=MID)
LAB = [("推进尾焰 thrust（主推 + 外挂舱，−X）", P_["thrust_main"][0] - 120, P_["thrust_main"][2]), ("金属命中 metal_hit", -300, 4.1), ("设备故障火花 fault_spark", 5, 63.6),
       ("炮口闪光 muzzle（+X）", P_["muzzle_r"][0] + 30, P_["muzzle_r"][2]), ("短曳光 tracer（头部在 +X）", hx - 150, P_["muzzle_r"][2])]
for i, (t, xc, zc) in enumerate(LAB):
    ax, ay = px(xc, zc); ax += 40; ay += TOP; up = i % 2 == 0; ty = TOP - 38 if up else TOP + HB + 14; tx = max(40, min(WB - 300, ax - 80))
    d.line(((ax, ay), (tx + 60, ty + (30 if up else 0))), fill=(150, 150, 150), width=1); d.text((tx, ty), t, font=F(19), fill=INK)
x0, y0 = 60, TOP + HB + 70
d.line((x0, y0, x0 + 500 * s, y0), fill=INK, width=3)
for m in range(6): d.line((x0 + m * 100 * s, y0 - 8, x0 + m * 100 * s, y0 + 8), fill=INK, width=2); d.text((x0 + m * 100 * s - 5, y0 + 10), str(m), font=F(15), fill=INK)
d.text((x0 + 500 * s + 12, y0 - 4), "m", font=F(17), fill=INK)
S.save(os.path.join(PV, "GP008-scale-chart.png"), optimize=True); print("SHEET scale", S.size, flush=True)
print("GP008_PREVIEWS_OK", flush=True)
