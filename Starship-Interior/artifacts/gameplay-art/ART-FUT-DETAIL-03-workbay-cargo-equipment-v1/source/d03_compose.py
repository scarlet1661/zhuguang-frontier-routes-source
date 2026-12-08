# ART-FUT-DETAIL-03 (Claude): review boards from the d03_render.py pictures of one group (same camera / same exposure side by side,
# labelled) and a sheet of the atlas. Boards: board_views (every view: original | new LOD0), board_lod (LOD0 / 1 / 2 at the review LOD
# views), board_wire_normal (readable wireframes and normals), sheet_atlas. Pixels are only scaled and placed, never retouched.
# (The frozen staging-p1 carries the earlier P1-only version of this script.)
# Usage: python d03_compose.py <render dir> <textures dir> <atlas name, e.g. T_D03_WorkbayA> <out dir> <TAG>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RD, TD, TN, OUT, TAG = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from d03_groups import REVIEW
RL = json.load(open(os.path.join(RD, "render-log.json"), encoding="utf-8")); RV = REVIEW[TAG]
try: FONT = ImageFont.truetype("arial.ttf", 22)
except OSError: FONT = ImageFont.load_default()
def tile(path, w, label):
    im = Image.open(path).convert("RGB"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 34], fill=(0, 0, 0)); d.text((10, 6), label, fill=(255, 255, 255), font=FONT); return im
def board(name, rows, w):
    tiles = [[tile(os.path.join(RD, f), w, lab) for f, lab in row] for row in rows]; W = max(sum(t.width for t in r) + 8 * (len(r) - 1) for r in tiles)
    H = sum(max(t.height for t in r) for r in tiles) + 8 * (len(tiles) - 1); out = Image.new("RGB", (W, H), (24, 24, 24)); y = 0
    for r in tiles:
        x = 0
        for t in r: out.paste(t, (x, y)); x += t.width + 8
        y += max(t.height for t in r) + 8
    out.save(os.path.join(OUT, name + ".png")); return {"board": name + ".png", "tiles": [[f for f, _ in row] for row in rows]}
cams = list(RL["cameras"])
LOG = [board("board_views", [[("beauty_%s_before.png" % c, "%s | original parts" % c), ("beauty_%s_LOD0.png" % c, "%s | new LOD0" % c)] for c in cams], 960),
       board("board_lod", [[("beauty_%s_LOD%d.png" % (c, l), "%s LOD%d" % (c, l)) for l in range(3)] for c in RV["lod"]], 720),
       board("board_wire_normal", [[("wire_%s_original.png" % RV["wire"][0], "wire: %s | original" % RV["wire"][0]), ("wire_%s_LOD0.png" % RV["wire"][0], "wire: %s | new LOD0" % RV["wire"][0]),
                                    ("wire_%s_LOD2.png" % RV["wire"][0], "wire: %s | new LOD2" % RV["wire"][0])]] +
                                  [[("wire_%s_original.png" % c, "wire: %s | original" % c), ("wire_%s_LOD0.png" % c, "wire: %s | new LOD0" % c)] for c in RV["wire"][1:]] +
                                  [[("normal_%s_original.png" % RV["normal"], "normals: %s | original" % RV["normal"]), ("normal_%s_LOD0.png" % RV["normal"], "normals: %s | new LOD0" % RV["normal"])]], 720)]
maps = [(os.path.join(TD, "%s_%s.png" % (TN, k)), "%s %s" % (TN, k)) for k in ("BaseColor", "ORM", "Normal")]
tiles = [tile(p, 1024, lab) for p, lab in maps]; out = Image.new("RGB", (sum(t.width for t in tiles) + 16, max(t.height for t in tiles)), (24, 24, 24)); x = 0
for t in tiles: out.paste(t, (x, 0)); x += t.width + 8
out.save(os.path.join(OUT, "sheet_atlas.png")); LOG.append({"board": "sheet_atlas.png", "tiles": [os.path.basename(p) for p, _ in maps]})
json.dump(LOG, open(os.path.join(OUT, "compose-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("D03_COMPOSE_OK", len(LOG))
