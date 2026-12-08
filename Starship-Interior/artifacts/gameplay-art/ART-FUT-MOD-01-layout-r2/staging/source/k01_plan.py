# ART-FUT-MOD-01 (Claude, layout study): K-01 deck plan drawn from the installed Unreal snapshot (SourceData/import-manifest.json),
# UE centimetres, X = bow (+) / stern (-), Y = starboard (+) / port (-), Z up from the deck (0). Read-only.
#   grey fill      visual parts that occupy the body-height band (z 20 .. 190 cm) - furniture, equipment, walls
#   red outline    non-trigger colliders in the same band - what actually blocks the player / a future NPC capsule
#   faint outline  floor-only parts (top below 15 cm): deck marks, aisle lines
#   dots           interaction labels ([E] terminals), zone labels
# Exterior shell, drives, landing gear, boarding stair / freight lift mechanisms outside the liner are left out of the fill (they are
# drawn only where they cross the band inside the liner). Usage: python k01_plan.py <SourceData dir> <out png> <font ttf> [overlay json]
import sys, os, json, re
from PIL import Image, ImageDraw, ImageFont
SD, OUT, FONT = sys.argv[1:4]; OV = json.load(open(sys.argv[4], encoding="utf-8")) if len(sys.argv) > 4 else None
m = json.loads(open(os.path.join(SD, "import-manifest.json"), "rb").read().decode("utf-8-sig"))
X0, X1, Y0, Y1, SC = -1010.0, 1080.0, -360.0, 560.0, 1.0                                   # plan window (cm) and px per cm
PAD = 60; Wd, Ht = int((X1 - X0) * SC) + 2 * PAD, int((Y1 - Y0) * SC) + 2 * PAD + 260
def P(x, y): return (PAD + (x - X0) * SC, PAD + (Y1 - y) * SC)                          # bow to the right, starboard up
im = Image.new("RGB", (Wd, Ht), (246, 246, 242)); d = ImageDraw.Draw(im, "RGBA"); F = lambda s: ImageFont.truetype(FONT, s)
SKIP = re.compile(r"Exterior|Hull_|HullArmor|Drive|Fairing|FormedSkin|FixedSkin|ContinuousPressureLiner|Calibration|CoverCal|P4aCal|GearCover|RCS_|ManeuverBanks|Cowl_|Shell$|Glazing|Canopy")
def band(b0, b1, lo=20.0, hi=190.0): return b1[2] > lo and b0[2] < hi
for p in m["parts"]:
    if SKIP.search(p["sourcePath"]): continue
    b0, b1 = p["boundsMin"], p["boundsMax"]
    if b1[0] < X0 or b0[0] > X1: continue
    if band(b0, b1): d.rectangle((*P(b0[0], b1[1]), *P(b1[0], b0[1])), fill=(120, 128, 130, 70), outline=(90, 96, 98, 120))
    elif b1[2] < 15 and b0[2] > -15: d.rectangle((*P(b0[0], b1[1]), *P(b1[0], b0[1])), outline=(150, 140, 110, 160))
for c in m["colliders"]:
    if c.get("trigger"): continue
    b0, b1 = c["boundsMin"], c["boundsMax"]
    if band(b0, b1) and b0[0] > -990 and abs(b0[1]) < 345 and abs(b1[1]) < 345 and not re.search(r"ExteriorHullCollision|Collision piece|Collision solid", c["sourcePath"]): d.rectangle((*P(b0[0], b1[1]), *P(b1[0], b0[1])), outline=(200, 40, 40, 200), width=2)
d.rectangle((*P(-982, 332), *P(428, -332)), outline=(30, 60, 70), width=3)                 # pressure liner (habitat / cargo / service envelope)
for x in range(-1000, 1081, 100):
    d.line((*P(x, Y0), *P(x, Y0 + 12)), fill=(80, 80, 80)); d.text((P(x, Y0)[0] - 14, P(x, Y0)[1] + 4), "%d" % (x / 100), font=F(14), fill=(80, 80, 80))
d.text((PAD, 14), "K-01 甲板平面（Unreal 快照 import-manifest，UE 厘米；船首向右、右舷向上；网格 1 m；灰 = 身高带 0.2–1.9 m 内的物件，红框 = 碰撞体）", font=F(22), fill=(20, 30, 34))
for l in m["labels"]:
    t = l["text"].split("\n")[0]; x, y = l["origin"][0], l["origin"][1]
    if not (X0 < x < X1 and Y0 < y < Y1): continue
    key = "[ E ]" in l["text"] or re.search(r"FLIGHT|HABITAT|CARGO|SERVICE|AIRLOCK|PILOT", l["text"])
    if "[ E ]" in t: continue
    if re.search(r"终端|系统诊断|冷却泵组|生命保障|备件清单|委托|装卸|值班日志|生活区|货舱|维修区|驾驶|气闸|冷链机组|C-02 冷却泵|过滤|供电", t):
        d.ellipse((*P(x - 6, y + 6), *P(x + 6, y - 6)), fill=(30, 110, 120)); d.text((P(x, y)[0] + 6, P(x, y)[1] - 8), t[:14], font=F(13), fill=(20, 70, 80))
if OV:
    for o in OV["boxes"]:
        b0, b1 = o["min"], o["max"]; col = tuple(o.get("rgba", (40, 120, 220, 90)))
        d.rectangle((*P(b0[0], b1[1]), *P(b1[0], b0[1])), fill=col, outline=col[:3] + (255,), width=3)
        d.text((P(b0[0], b1[1])[0] + 3, P(b0[0], b1[1])[1] + 2), o["tag"], font=F(15), fill=col[:3] + (255,))
    for o in OV.get("circles", []):                                                       # r2: capsule footprints (plan circles)
        (cx, cy), r = o["c"], o["r"]; col = tuple(o.get("rgba", (40, 120, 220, 110)))
        d.ellipse((*P(cx - r, cy + r), *P(cx + r, cy - r)), fill=col, outline=col[:3] + (255,), width=3)
        d.text((P(cx + r, cy + r)[0] + 2, P(cx + r, cy + r)[1]), o["tag"], font=F(15), fill=col[:3] + (255,))
    yy = int((Y1 - Y0) * SC) + 2 * PAD + 10
    for i, line in enumerate(OV.get("legend", [])): d.text((PAD, yy + i * 26), line, font=F(19), fill=(20, 30, 34))
im.save(OUT); print("PLAN_OK", OUT)
