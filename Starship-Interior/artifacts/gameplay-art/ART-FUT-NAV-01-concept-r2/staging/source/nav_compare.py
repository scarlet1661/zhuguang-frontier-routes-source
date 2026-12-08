# ART-FUT-NAV-01 r2 (Claude): same-size greyscale comparison for MAIN-174 item 2 - the three glyphs that read alike at 24 px in r1
# (quantum exit, approach, brake) next to their r2 versions, on the HUD dark panel and on a light ground, at 24 px (also shown x4
# nearest-neighbour so the pixels can be judged) and 48 px; then all 13 r2 glyphs at 24 px on both grounds. Design preview, not Unreal.
# Usage: python nav_compare.py <r1 icons dir> <r2 icons dir> <out png> <font ttf>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
R1, R2, OUT, FONT = sys.argv[1:5]; F = lambda s: ImageFont.truetype(FONT, s)
DARK, LIGHT, INK_D, INK_L = (19, 34, 42), (232, 239, 236), (232, 239, 236), (19, 34, 42)
def glyph(d, key, px, ink):
    a = Image.open(os.path.join(d, "64", key + ".png")).getchannel("A")
    a = a.resize((px, px), Image.LANCZOS); return Image.new("RGB", (px, px), ink), a
W, H = 1900, 1120; im = Image.new("RGB", (W, H), (246, 246, 242)); dr = ImageDraw.Draw(im)
dr.text((30, 20), "NAV-01 r2 · 24 px 轮廓区分（灰度，同尺寸，深底 = HUD bg.panel，浅底 = text.primary）· 设计预览，非 Unreal 实机", font=F(24), fill=(20, 30, 34))
CH = ["nav_q_exit", "nav_approach", "nav_brake"]; NAMES = {"nav_q_exit": "量子退出：r2 缺口环", "nav_approach": "进近：r2 泊位框", "nav_brake": "制动：r2 距离刻度"}
y = 80
for bg, ink, label in ((DARK, INK_D, "深底"), (LIGHT, INK_L, "浅底")):
    dr.rectangle((30, y, W - 30, y + 230), fill=bg); dr.text((40, y + 8), label, font=F(18), fill=ink)
    for i, k in enumerate(CH):
        x0 = 120 + i * 590
        dr.text((x0, y + 8), NAMES[k], font=F(18), fill=ink)
        for j, (ver, d) in enumerate((("r1", R1), ("r2", R2))):
            xx = x0 + j * 280; dr.text((xx, y + 40), ver, font=F(16), fill=ink)
            t, a = glyph(d, k, 24, ink); im.paste(t, (xx, y + 70), a)                                     # true 24 px
            big = Image.new("RGB", (24, 24), bg); big.paste(t, (0, 0), a); im.paste(big.resize((96, 96), Image.NEAREST), (xx + 40, y + 70))   # x4 nearest
            t, a = glyph(d, k, 48, ink); im.paste(t, (xx + 150, y + 70), a)
    y += 250
dr.text((30, y + 4), "r2 全部 13 个图标，24 px 实际尺寸（上：深底，下：浅底）；其余 10 个与 r1 逐字节相同", font=F(18), fill=(20, 30, 34)); y += 40
keys = [r["key"] for r in json.load(open(os.path.join(R2, "icons.json"), encoding="utf-8"))]
for bg, ink in ((DARK, INK_D), (LIGHT, INK_L)):
    dr.rectangle((30, y, W - 30, y + 110), fill=bg)
    for i, k in enumerate(keys):
        x = 50 + i * 140; t, a = glyph(R2, k, 24, ink); im.paste(t, (x + 40, y + 14), a)
        big = Image.new("RGB", (24, 24), bg); big.paste(t, (0, 0), a); im.paste(big.resize((48, 48), Image.NEAREST), (x + 28, y + 44))
        dr.text((x, y + 94), k.replace("nav_", ""), font=F(12), fill=ink)
    y += 125
im.save(OUT); print("NAV_COMPARE_OK", OUT)
