# ART-FUT-DETAIL-03 (Claude): one labelled greybox board per group from d03_grey_render.py (rows = views: original | new LOD0 | new LOD2).
# Pixels are only scaled and placed, never retouched.
# Usage: python d03_grey_compose.py <grey render dir> <out png>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RD, OUTP = sys.argv[1:3]; LOG = json.load(open(os.path.join(RD, "grey-render-log.json"), encoding="utf-8"))
try: FONT = ImageFont.truetype("arial.ttf", 20)
except OSError: FONT = ImageFont.load_default()
def tile(path, w, label):
    im = Image.open(path).convert("RGB"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 30], fill=(0, 0, 0)); d.text((8, 5), label, fill=(255, 255, 255), font=FONT); return im
rows = []
for cam in LOG["cameras"]:
    rows.append([tile(os.path.join(RD, "grey_%s_%s.png" % (cam, v)), 640, "%s | %s" % (cam, {"before": "original", "LOD0": "greybox LOD0", "LOD2": "greybox LOD2"}[v])) for v in ("before", "LOD0", "LOD2")])
W = max(sum(t.width for t in r) + 8 * (len(r) - 1) for r in rows); H = sum(max(t.height for t in r) for r in rows) + 8 * (len(rows) - 1); out = Image.new("RGB", (W, H), (24, 24, 24)); y = 0
for r in rows:
    x = 0
    for t in r: out.paste(t, (x, y)); x += t.width + 8
    y += max(t.height for t in r) + 8
out.save(OUTP); print("D03_GREY_COMPOSE_OK", len(rows))
