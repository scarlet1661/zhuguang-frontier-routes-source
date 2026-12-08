# ART-FUT-DETAIL-02 P3 / P4 (Claude): review boards from the p34_render.py pictures (same camera / same exposure side by side, labelled) and
# a sheet of atlas B. Pixels are only scaled and placed, never retouched.
# Usage: python p34_compose.py <render dir> <textures dir> <out dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RD, TD, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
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
def lods(cam, title): return [("beauty_%s_LOD0.png" % cam, "%s LOD0" % title), ("beauty_%s_LOD1.png" % cam, "%s LOD1" % title), ("beauty_%s_LOD2.png" % cam, "%s LOD2" % title)]
LOG = [board("board_seat_views", [ba("seat_down_169", "seat 76deg 16:9 tilt"), ba("seat_down_1610", "seat 76deg 16:10 tilt"), ba("seat_fwd", "seat 76deg forward")], 960),
       board("board_p3_controls", [ba("right_stack", "P3 right stick"), ba("left_stack", "P3 left throttle"), ba("left_keys", "P3 left keys"), ba("right_keys", "P3 right keys"), ba("centre_strip", "P3 switch strip")], 960),
       board("board_p4_inserts", [ba("inserts_overview", "P4 insert pads"), ba("seat_down_169", "P4 from the seat")], 960),
       board("board_lod", [lods("right_stack", "right stick"), lods("left_stack", "left throttle"), lods("inserts_overview", "inserts")], 720),
       board("board_wire_normal", [[("wire_right_stack_original.png", "wire: right stick | original"), ("wire_right_stack_LOD0.png", "wire: right stick | new LOD0"), ("wire_right_stack_LOD2.png", "wire: right stick | new LOD2")],
                                   [("wire_left_stack_original.png", "wire: left throttle | original"), ("wire_left_stack_LOD0.png", "wire: left throttle | new LOD0")],
                                   [("wire_left_keys_original.png", "wire: keys | original"), ("wire_left_keys_LOD0.png", "wire: keys | new LOD0")],
                                   [("normal_right_stack_original.png", "normals: right stick | original"), ("normal_right_stack_LOD0.png", "normals: right stick | new LOD0")]], 720)]
LOG.append(board("board_throttle_support", [[("beauty_%s_%s.png" % (v, s), "%s | %s" % (v.replace("throttle_", "throttle head, "), "original" if s == "before" else "new " + s)) for s in ("before", "LOD0", "LOD1", "LOD2")]
                                            for v in ("throttle_above", "throttle_grazing", "throttle_below")], 640))
maps = [(os.path.join(TD, "T_K01_EquipB_%s.png" % k), "atlas B %s (P3 + P4)" % k) for k in ("BaseColor", "ORM", "Normal")]
tiles = [tile(p, 1024, lab) for p, lab in maps]; out = Image.new("RGB", (sum(t.width for t in tiles) + 16, max(t.height for t in tiles)), (24, 24, 24)); x = 0
for t in tiles: out.paste(t, (x, 0)); x += t.width + 8
out.save(os.path.join(OUT, "sheet_atlas_B.png")); LOG.append({"board": "sheet_atlas_B.png", "tiles": [os.path.basename(p) for p, _ in maps]})
json.dump(LOG, open(os.path.join(OUT, "compose-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("P34_COMPOSE_OK", len(LOG))
