# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): before / after contact sheet from the g006_backview.py renders (PIL only).
# Top row r2 (staging-p1-r2), bottom row r3 (staging-p1-r3), one column per shot, same camera and frame in both rows.
# Usage: python g006_backsheet.py <renders dir> <out png> <title> <shot,shot,...>   (shot = clip:frame:azimuth:lod as given to g006_backview.py)
import sys, os
from PIL import Image, ImageDraw, ImageFont
D, OUTP, TITLE, SHOTS = sys.argv[1], sys.argv[2], sys.argv[3], [s.split(":") for s in sys.argv[4].split(",")]
def font(sz):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
F1, F2 = font(22), font(17); VIEW = {"180": "back", "215": "back-left 35deg", "145": "back-right 35deg", "35": "front-right 35deg (check)"}
tiles = [[Image.open(os.path.join(D, "%s_%s_f%03d_az%s_lod%s.png" % (v, c[9:], int(f), az, l))).convert("RGB") for c, f, az, l in SHOTS] for v in ("r2", "r3")]
w, h = tiles[0][0].size; top, left = 74, 150; out = Image.new("RGB", (left + w * len(SHOTS), top + 2 * h), (24, 26, 30)); dr = ImageDraw.Draw(out)
dr.text((12, 10), TITLE, fill=(240, 240, 240), font=F1)
for k, (c, f, az, l) in enumerate(SHOTS):
    dr.text((left + k * w + 8, 44), "LOD%s %s f%s (%.2fs) %s" % (l, c[9:], f, int(f) / 30.0, VIEW.get(az, az + "deg")), fill=(255, 210, 90), font=F2)
for r, lab in enumerate(("r2 before\n(staging-p1-r2)", "r3 after\n(staging-p1-r3)")):
    dr.multiline_text((10, top + r * h + h // 2 - 20), lab, fill=(240, 240, 240), font=F2)
    for k, im in enumerate(tiles[r]): out.paste(im, (left + k * w, top + r * h))
out.save(OUTP, optimize=True); print("G006_BACKSHEET_OK", OUTP, out.size, flush=True)
