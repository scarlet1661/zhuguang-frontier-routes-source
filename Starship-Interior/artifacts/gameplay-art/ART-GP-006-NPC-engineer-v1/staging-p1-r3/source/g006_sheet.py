# ART-GP-006-NPC engineer v1 (Claude): compose the side-view gait frames into one contact sheet, with the +/-30 cm radial envelope
# (dashed, exact: the orthographic camera is only pitched, so image x = world x) from the camera mapping recorded by g006_gait.py.
# Usage: python g006_sheet.py <frame prefix> <out png> <title>
import sys, json
from PIL import Image, ImageDraw, ImageFont
PRE, OUTP, TITLE = sys.argv[1], sys.argv[2], sys.argv[3]
M = json.load(open(PRE + "_meta.json")); RX, RY = M["res"]; OS = M["orthoScaleM"]; ppm = max(RX, RY) / OS   # pixels per metre (ortho scale spans the longer side)
def px(x_m): return RX / 2 + x_m * ppm
def py(z_m): return RY / 2 - (z_m - M["camCenterZ"]) * ppm
try: FT = ImageFont.truetype("arial.ttf", 15); FS = ImageFont.truetype("arial.ttf", 12)
except OSError: FT = FS = ImageFont.load_default()
n = len(M["frames"]); W = Image.new("RGB", (RX * n, RY + 64), (238, 238, 236)); D = ImageDraw.Draw(W)
T = None
for i, f in enumerate(M["frames"]):
    im = Image.open("%s_f%03d.png" % (PRE, f)).convert("RGB"); W.paste(im, (i * RX, 40)); d = ImageDraw.Draw(W)
    for xm in (-0.30, 0.30):
        x = i * RX + px(xm)
        for y in range(40, 40 + RY, 10): d.line([(x, y), (x, y + 5)], fill=(200, 40, 40), width=1)
    d.text((i * RX + 8, 44), "frame %d  t=%.3f s" % (f, f / M["fps"]), fill=(20, 20, 20), font=FS)
D.text((8, 10), TITLE, fill=(10, 10, 10), font=FT)
D.text((8, RY + 44), "dashed red: radial envelope x = +/-30 cm (contract idleWalkRadialExtentMaxCm); ground ticks every 10 cm move with the ground at -%.1f cm/s" % M["speedCmS"], fill=(40, 40, 40), font=FS)
W.save(OUTP); print("G006_SHEET_OK", OUTP, W.size)
