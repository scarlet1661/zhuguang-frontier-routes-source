# ART-FUT-DETAIL-02 display shells (Claude): review boards from the shell_render.py pictures (same camera / same exposure side by side,
# labelled) and a sheet of the full atlas A (both halves). Pixels are only scaled and placed, never retouched. Derived from p1_compose.py.
# Usage: python shell_compose.py <render dir> <textures dir> <out dir> <P1|P2>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
RD, TD, OUT, BATCH = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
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
def ba(cam, title): return [("beauty_%s_before.png" % cam, "%s | original 9 parts" % title), ("beauty_%s_LOD0.png" % cam, "%s | new %s LOD0" % (title, BATCH))]
LOG = [board("board_seat_views", [ba("seat_down_169", "seat 76deg 16:9 tilt"), ba("seat_down_1610", "seat 76deg 16:10 tilt"), ba("seat_fwd", "seat 76deg forward"),
                                  ba("seat_at_screen", "seat 76deg turned to this display")], 960),
       board("board_mid_near_far", [ba("mid", "mid 55deg"), ba("near_clip_handle", "near: lower-left clip + handle"), ba("near_hood", "near: hood + upper-right clip"), ba("far", "far 60deg")], 960),
       board("board_lod", [[("beauty_mid_LOD0.png", "mid LOD0"), ("beauty_mid_LOD1.png", "mid LOD1"), ("beauty_mid_LOD2.png", "mid LOD2")],
                           [("beauty_far_LOD0.png", "far LOD0"), ("beauty_far_LOD1.png", "far LOD1"), ("beauty_far_LOD2.png", "far LOD2")]], 720),
       board("board_wire_normal", [[("wire_near_clip_handle_original.png", "wire: clip + handle | original"), ("wire_near_clip_handle_LOD0.png", "wire: clip + handle | new LOD0")],
                                   [("wire_near_hood_original.png", "wire: hood end | original"), ("wire_near_hood_LOD0.png", "wire: hood end | new LOD0"), ("wire_near_hood_LOD2.png", "wire: hood end | new LOD2")],
                                   [("normal_near_clip_handle_original.png", "normals near | original"), ("normal_near_clip_handle_LOD0.png", "normals near | new LOD0")]], 960)]
maps = [(os.path.join(TD, "T_K01_EquipA_%s.png" % k), "atlas A %s (P1 left half, P2 right half)" % k) for k in ("BaseColor", "ORM", "Normal")]
tiles = [tile(p, 1024, lab) for p, lab in maps]; out = Image.new("RGB", (sum(t.width for t in tiles) + 16, max(t.height for t in tiles)), (24, 24, 24)); x = 0
for t in tiles: out.paste(t, (x, 0)); x += t.width + 8
out.save(os.path.join(OUT, "sheet_atlas_A.png")); LOG.append({"board": "sheet_atlas_A.png", "tiles": [os.path.basename(p) for p, _ in maps]})
json.dump(LOG, open(os.path.join(OUT, "compose-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("SHELL_COMPOSE_OK", len(LOG))
