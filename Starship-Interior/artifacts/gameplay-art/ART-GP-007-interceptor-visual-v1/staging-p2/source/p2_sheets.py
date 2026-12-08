# ART-GP-007-P2 (Claude): compose the two preview sheets from the Cycles CPU renders (PIL only; labels stay outside the model).
#   GP007-P2-before-after.png : P1 grey / P2 closed / P2 open proposal, P1 view directions A and B, one fixed frame per view.
#   GP007-P2-distance-lods.png: full craft at ~600 / 200 / 60 px projected length, LOD0 / LOD1 / LOD2 with one camera per size,
#                               native pixels plus a x4 nearest-neighbour inset of the 60 px column; silhouette XOR against LOD0.
# Writes previews/*.png and reports/lod-silhouette.json.
# Usage: python p2_sheets.py <renders dir> <previews dir> <reports dir> <font .ttc>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, PV, RP, FONT = sys.argv[1:5]; os.makedirs(PV, exist_ok=True); os.makedirs(RP, exist_ok=True)
def F(s): return ImageFont.truetype(FONT, s)
BG, INK, MID = (52, 54, 58), (236, 236, 232), (170, 172, 176)
def im(n): return Image.open(os.path.join(RD, n + ".png")).convert("RGBA")
def bbox(ims):
    b = [i.getchannel("A").getbbox() for i in ims]; return (min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b))
# ---------------------------------------------------------------- sheet 1
rows = [("A", "视角 A：右舷前上方（沿用 P1 拼板）"), ("B", "视角 B：右舷前下方（沿用 P1 拼板）")]
cols = [("p1_%s_closed", "P1 灰模（冻结）"), ("p2_%s_closed", "P2 外观 · 闭合（交付默认）"), ("p2_%s_open", "P2 外观 · 开启提案（门 90°，炮管 +99.83 cm）")]
tiles = []
for v, title in rows:
    ims = [im(c % v) for c, _ in cols]; b = bbox(ims); b = (b[0] - 20, b[1] - 20, b[2] + 20, b[3] + 20); tiles.append((title, [i.crop(b) for i in ims]))
tw = max(t.width for _, ims in tiles for t in ims); W = 40 + 3 * tw + 2 * 30 + 40; H = 130 + sum(max(t.height for t in ims) + 90 for _, ims in tiles) + 80
S = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(S)
d.text((40, 26), "ART-GP-007-P2 拦截艇外观候选 · 同机位同曝光前后对照（P1 灰模 → P2 PBR，LOD0）", font=F(32), fill=INK)
d.text((40, 72), "Cycles CPU 渲染，固定灯光 / 世界 / 曝光（Standard），正交机位与 P1 拼板方向一致；不是 Unreal / GPU 画面", font=F(20), fill=MID)
y = 130
for title, ims in tiles:
    d.text((40, y), title, font=F(24), fill=INK); y += 40
    for k, t in enumerate(ims):
        x = 40 + k * (tw + 30); d.text((x, y), cols[k][1], font=F(20), fill=MID); S.paste(t, (x, y + 34), t)
    y += max(t.height for t in ims) + 50
d.text((40, y), "LOD0：固定件只在可见凸边加向内倒角，运动件（炮管、两门）几何与 P1 逐顶点相同；开启姿态只是提案数据的演示。", font=F(19), fill=MID)
S.save(os.path.join(PV, "GP007-P2-before-after.png"), optimize=True)
# ---------------------------------------------------------------- sheet 2 + silhouette XOR
SIL = {"method": "alpha > 0.5 masks of the Cycles renders, one camera per size framed on LOD0; XOR pixels against LOD0", "sizes": {}}
grid = []
for px in (600, 200, 60):
    ims = [im("p2_lod%d_%dpx" % (l, px)) for l in range(3)]; masks = [np.asarray(i.getchannel("A")) > 127 for i in ims]
    bb = ims[0].getchannel("A").getbbox(); length = bb[2] - bb[0]
    SIL["sizes"]["%dpx" % px] = {"measuredLengthPx": int(length), "pixelsLOD0": int(masks[0].sum()),
                                 "xorVsLOD0": {"LOD1": int((masks[1] ^ masks[0]).sum()), "LOD2": int((masks[2] ^ masks[0]).sum())},
                                 "xorFraction": {"LOD1": round(float((masks[1] ^ masks[0]).sum() / masks[0].sum()), 4), "LOD2": round(float((masks[2] ^ masks[0]).sum() / masks[0].sum()), 4)}}
    grid.append((px, ims))
json.dump(SIL, open(os.path.join(RP, "lod-silhouette.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
cw = [max(max(i.width for i in ims), 210) for _, ims in grid]; rh = max(i.height for i in grid[0][1])   # columns at least as wide as their labels
W2 = 40 + 170 + sum(cw) + 3 * 40 + 4 * grid[2][1][0].width + 40; H2 = 140 + 3 * (rh + 40) + 120
S2 = Image.new("RGB", (W2, H2), BG); d2 = ImageDraw.Draw(S2)
d2.text((40, 26), "ART-GP-007-P2 · 远近识别与三档 LOD（同曝光、同机位，原生像素）", font=F(32), fill=INK)
d2.text((40, 72), "列：船体投影长约 600 / 200 / 60 px（实测见下），最右为 60 px 列放大 4 倍（最近邻）；行：LOD0 / LOD1 / LOD2。CPU 渲染，不定运行时切换阈值", font=F(20), fill=MID)
x0 = 40 + 170
for c, (px, ims) in enumerate(grid):
    x = x0 + sum(cw[:c]) + c * 40; d2.text((x, 110), "%d px（实测 %d px）" % (px, SIL["sizes"]["%dpx" % px]["measuredLengthPx"]), font=F(19), fill=MID)
    for l, i in enumerate(ims): S2.paste(i, (x, 140 + l * (rh + 40)), i)
xz = x0 + sum(cw) + 3 * 40; d2.text((xz, 110), "60 px ×4", font=F(19), fill=MID)
for l, i in enumerate(grid[2][1]):
    z = i.resize((i.width * 4, i.height * 4), Image.NEAREST); S2.paste(z, (xz, 140 + l * (rh + 40)), z)
for l in range(3):
    s = "LOD%d" % l
    if l: s += "\nXOR %.2f%% / %.2f%% / %.2f%%" % tuple(100 * SIL["sizes"]["%dpx" % p]["xorFraction"]["LOD%d" % l] for p in (600, 200, 60))
    d2.multiline_text((40, 140 + l * (rh + 40) + 10), s, font=F(19), fill=INK, spacing=6)
d2.text((40, H2 - 90), "XOR = 与 LOD0 轮廓不重合的像素占 LOD0 像素的比例（600 / 200 / 60 px）；世界空间表面偏差见 reports/lod-check.json", font=F(19), fill=MID)
S2.save(os.path.join(PV, "GP007-P2-distance-lods.png"), optimize=True)
print("P2_SHEETS_OK", {k: (v["measuredLengthPx"], v["xorFraction"]) for k, v in SIL["sizes"].items()}, flush=True)
