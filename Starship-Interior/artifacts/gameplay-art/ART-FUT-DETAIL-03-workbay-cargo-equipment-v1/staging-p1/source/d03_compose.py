# ART-FUT-DETAIL-03 (Claude): review boards from the d03_render.py pictures (same camera / same exposure side by side, labelled) and a
# sheet of the group atlas. Pixels are only scaled and placed, never retouched.
# Usage: python d03_compose.py <render dir> <textures dir> <atlas name, e.g. T_D03_WorkbayA> <out dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RD, TD, TN, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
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
def ba(cam, title): return [("beauty_%s_before.png" % cam, "%s | original parts" % title), ("beauty_%s_LOD0.png" % cam, "%s | new LOD0" % title)]
def lods(cam, title): return [("beauty_%s_LOD%d.png" % (cam, l), "%s LOD%d" % (title, l)) for l in range(3)]
LOG = [board("board_walking_views", [ba("service_aisle", "contract service_aisle"), ba("walk_front_2m", "walk 2 m front, eye 168"), ba("walk_oblique_fwd", "walk oblique forward"),
                                     ba("walk_oblique_aft", "walk oblique aft"), ba("walk_far", "walk ~3.5 m"), ba("service_rear", "contract service_rear")], 960),
       board("board_details", [ba("canister_close", "canister + collars"), ba("top_close", "tag plates + top collars"), ba("plinth_close", "kick plinth"), ba("rail_close", "mount rail")], 960),
       board("board_lod", [lods("walk_front_2m", "walk 2 m"), lods("walk_far", "walk ~3.5 m"), lods("service_aisle", "service_aisle")], 720),
       board("board_wire_normal", [[("wire_walk_front_2m_original.png", "wire: 2 m | original"), ("wire_walk_front_2m_LOD0.png", "wire: 2 m | new LOD0"), ("wire_walk_front_2m_LOD2.png", "wire: 2 m | new LOD2")],
                                   [("wire_canister_close_original.png", "wire: canister | original"), ("wire_canister_close_LOD0.png", "wire: canister | new LOD0")],
                                   [("normal_walk_front_2m_original.png", "normals: 2 m | original"), ("normal_walk_front_2m_LOD0.png", "normals: 2 m | new LOD0")]], 720)]
maps = [(os.path.join(TD, "%s_%s.png" % (TN, k)), "%s %s" % (TN, k)) for k in ("BaseColor", "ORM", "Normal")]
tiles = [tile(p, 1024, lab) for p, lab in maps]; out = Image.new("RGB", (sum(t.width for t in tiles) + 16, max(t.height for t in tiles)), (24, 24, 24)); x = 0
for t in tiles: out.paste(t, (x, 0)); x += t.width + 8
out.save(os.path.join(OUT, "sheet_atlas.png")); LOG.append({"board": "sheet_atlas.png", "tiles": [os.path.basename(p) for p, _ in maps]})
json.dump(LOG, open(os.path.join(OUT, "compose-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("D03_COMPOSE_OK", len(LOG))
