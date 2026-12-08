# ART-FUT-MOD-01 (Claude): transverse section of K-01 through the captain's bunk (UE cm, plane x = X), looking toward the bow -
# every interior part whose box spans the plane is drawn as its y-z slice (grey), with the B1 / B2 bunk envelopes and the levels that
# decide them (bunk top, reading shelf, headliner, ceiling). Usage: python k01_section.py <SourceData> <conflicts json> <out png> <font> [x]
import sys, os, json, re
from PIL import Image, ImageDraw, ImageFont
SD, CJ, OUT, FONT = sys.argv[1:5]; XC = float(sys.argv[5]) if len(sys.argv) > 5 else 215.0
m = json.loads(open(os.path.join(SD, "import-manifest.json"), "rb").read().decode("utf-8-sig")); C = json.load(open(CJ, encoding="utf-8"))
SKIP = re.compile(r"Exterior|Hull_|HullArmor|Fairing|FormedSkin|FixedSkin|ContinuousPressureLiner|Calibration|Glazing|Canopy")
Y0, Y1, Z0, Z1, SC, PAD = -360.0, 360.0, -20.0, 320.0, 1.6, 70
W, H = int((Y1 - Y0) * SC) + 2 * PAD + 230, int((Z1 - Z0) * SC) + 2 * PAD + 120
def P(y, z): return (PAD + (Y1 - y) * SC, PAD + (Z1 - z) * SC)                         # looking toward the bow: starboard (+Y) on the left
im = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(im, "RGBA"); F = lambda s: ImageFont.truetype(FONT, s)
for p in m["parts"]:
    b0, b1 = p["boundsMin"], p["boundsMax"]
    if SKIP.search(p["sourcePath"]) or not (b0[0] <= XC <= b1[0]) or abs(b0[1]) > 345 or abs(b1[1]) > 345: continue
    d.rectangle((*P(b1[1], b1[2]), *P(b0[1], b0[2])), fill=(120, 128, 130, 70), outline=(80, 86, 88, 150))
d.rectangle((*P(332, 298), *P(-332, -8)), outline=(30, 60, 70), width=3)
for z, t in ((0, "甲板 0"), (80, "船长床垫面 0.80"), (180, "阅读架 1.80–1.86"), (236, "铺位顶板下沿 2.36"), (255, "生活区顶棚 2.55")):
    d.line((*P(345, z), *P(-345, z)), fill=(40, 90, 140, 120), width=1); d.text((P(-345, z)[0] + 6, P(-345, z)[1] - 10), t, font=F(16), fill=(30, 70, 110))
for c in C["candidates"]:
    if c["id"] not in ("B1", "B2"): continue
    for st, col in (("deployed", (210, 110, 20, 110)), ("use", (210, 40, 40, 50))):
        b0, b1 = c["states"][st]["min"], c["states"][st]["max"]
        d.rectangle((*P(b1[1], b1[2]), *P(b0[1], b0[2])), fill=col, outline=col[:3] + (255,), width=2)
    b0 = c["states"]["deployed"]["min"]; b1 = c["states"]["deployed"]["max"]; d.text((P(b1[1], b1[2])[0] + 4, P(b1[1], b1[2])[1] - 22), c["id"], font=F(20), fill=(170, 80, 10))
d.text((PAD, 16), "K-01 横剖面 x = %.0f cm（船长铺位中段），朝船首看：左 = 右舷，右 = 左舷；橙 = 候选铺位展开，红 = 其上方坐起空间" % XC, font=F(20), fill=(20, 30, 34))
b1h = next(c for c in C["candidates"] if c["id"] == "B1").get("headroomAboveUpperMattressCm"); b2h = next(c for c in C["candidates"] if c["id"] == "B2").get("headroomAboveMattressCm")
d.text((PAD, H - 100), "B1 上铺：床垫面 1.85 m 到铺位顶板下沿 2.36 m 只有 %.0f cm（坐起通常需 ≥ 60 cm），且压在 1.80 m 的阅读架和墙垫上 → 不可行" % b1h, font=F(18), fill=(20, 30, 34))
d.text((PAD, H - 70), "B2 顶棚下拉铺：上方 %.0f cm 可坐起，但展开时占据船长铺位上下侧和值班日志终端前站位 → 需要先定这两处的取舍" % b2h, font=F(18), fill=(20, 30, 34))
im.save(OUT); print("SECTION_OK", OUT)
