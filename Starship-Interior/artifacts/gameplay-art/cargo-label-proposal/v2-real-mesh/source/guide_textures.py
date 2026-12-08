# Cargo-label PROPOSAL v2 (Claude): frame-guide images for the preview renders only - the P2 / P3 zones from label-faces.json drawn as
# outlines (frame, colour band, icon cell with a cross, dashed blank text area). No goods icon, no text: these are not labels.
# Usage: python guide_textures.py <label-faces.json> <out dir>
import json, sys, os
from PIL import Image, ImageDraw
S = json.load(open(sys.argv[1], encoding="utf-8")); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); PX = 40
C_P = {"P2": (240, 180, 94), "P3": (214, 120, 220)}
for key, z in S["layouts_labelLocal_cm"].items():
    w, h = z["size"]; im = Image.new("RGB", (int(w * PX), int(h * PX)), (14, 34, 38)); d = ImageDraw.Draw(im)
    def L(u, v): return ((u + w / 2) * PX, (h / 2 - v) * PX)
    b = z["colourBand"]; d.rectangle([L(b["u"][0], b["v"][1]), L(b["u"][1], b["v"][0])], fill=(128, 136, 140))
    ic = z["iconCell"]; d.rectangle([L(ic["u"][0], ic["v"][1]), L(ic["u"][1], ic["v"][0])], outline=(94, 211, 197), width=6)
    d.line([L(ic["u"][0], ic["v"][1]), L(ic["u"][1], ic["v"][0])], fill=(94, 211, 197), width=3); d.line([L(ic["u"][0], ic["v"][0]), L(ic["u"][1], ic["v"][1])], fill=(94, 211, 197), width=3)
    t = z["textSafe"]; (x0, y0), (x1, y1) = L(t["u"][0], t["v"][1]), L(t["u"][1], t["v"][0])
    for x in range(int(x0), int(x1), 28): d.line([(x, y0), (min(x + 14, x1), y0)], fill=(236, 240, 238), width=5); d.line([(x, y1), (min(x + 14, x1), y1)], fill=(236, 240, 238), width=5)
    for y in range(int(y0), int(y1), 28): d.line([(x0, y), (x0, min(y + 14, y1))], fill=(236, 240, 238), width=5); d.line([(x1, y), (x1, min(y + 14, y1))], fill=(236, 240, 238), width=5)
    d.rectangle([0, 0, im.width - 1, im.height - 1], outline=C_P[key], width=8)
    im.save(os.path.join(OUT, "guide_%s.png" % key))
print("GUIDES_OK", OUT)
