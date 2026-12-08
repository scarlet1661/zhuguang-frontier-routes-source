# Cargo-label mounting-face PROPOSAL (Claude): placeholder label images for the preview renders only. Goods icons are the
# ART-GP-002 deliveries (white on transparent); the Chinese / unit text drawn here is a MOCK of Codex's runtime text and will NOT be
# baked into any formal label (formal labels leave the text area blank for runtime text). Sizes follow crate-faces.json:
# P1 16 x 5 cm (existing dark plate), P2 26 x 9 cm (new aisle-face panel), P3 30 x 20 cm (end face). 20 px per cm.
# Usage: python label_textures.py <ART-GP-002 icon dir (128)> <font dir> <out dir>
import os, sys
from PIL import Image, ImageDraw, ImageFont
ICONS, FONTS, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); PX = 20
def F(px, w="Medium"): return ImageFont.truetype(os.path.join(FONTS, "HarmonyOS_Sans_SC_%s.ttf" % w), px)
GOODS = {"food": ((112, 176, 72), "青禾食品 A", "食品"), "water": ((70, 150, 220), "饮用水", "水"), "medicine": ((226, 92, 92), "医疗物资", "药品"),
         "ore": ((186, 112, 64), "封装矿料 A", "矿料"), "parts": ((232, 172, 46), "采掘设备备件", "备件")}
BG, INK, SUB = (14, 34, 38), (226, 238, 234), (150, 176, 174)
def fit(d, text, px, w, weight="Medium"):
    while px > 8 and d.textlength(text, font=F(px, weight)) > w: px -= 1
    return F(px, weight)
def label(kind, good, units):
    col, name, short = GOODS[good]; w_cm, h_cm = {"P1": (16, 5), "P2": (26, 9), "P3": (30, 20)}[kind]; W, H = w_cm * PX, h_cm * PX
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im)
    band = int(.6 * PX) if kind != "P3" else PX
    d.rectangle([0, 0, band, H], fill=col + (255,))                                        # good colour: secondary cue only
    m = int(.35 * PX); icon_h = H - 2 * m if kind != "P3" else int(H * .55)
    ic = Image.open(os.path.join(ICONS, "good_%s.png" % good)).convert("RGBA").resize((icon_h, icon_h), Image.LANCZOS)
    ix, iy = (band + m, (H - icon_h) // 2) if kind != "P3" else ((W + band - icon_h) // 2, m)
    im.alpha_composite(ic, (ix, iy))
    if kind == "P1":
        tx = ix + icon_h + m; t = "%s · %d U" % (short, units); d.text((tx, H // 2), t, font=fit(d, t, int(2.3 * PX), W - tx - m), fill=INK, anchor="lm")
    elif kind == "P2":
        tx = ix + icon_h + m; d.text((tx, int(H * .36)), name, font=fit(d, name, int(3.0 * PX), W - tx - m), fill=INK, anchor="lm")
        d.text((tx, int(H * .76)), "%d U" % units, font=F(int(2.2 * PX), "Regular"), fill=SUB, anchor="lm")
    else:
        d.text((W // 2 + band // 2, int(H * .74)), name, font=fit(d, name, int(3.6 * PX), W - band - 2 * m), fill=INK, anchor="mm")
        d.text((W // 2 + band // 2, int(H * .90)), "%d U" % units, font=F(int(2.6 * PX), "Regular"), fill=SUB, anchor="mm")
    p = os.path.join(OUT, "LBL_%s_%s_%dU.png" % (kind, good, units)); im.convert("RGB").save(p); return p
n = 0
for good in GOODS:
    for kind in ("P1", "P2", "P3"):
        for u in (1, 4): label(kind, good, u); n += 1
print("LABELS_OK", n)
