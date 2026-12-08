# ART-FUT-DETAIL-01 console-shell-v1-r2 (Claude): LOD1 seam boards from Cycles CPU renders of the frozen r1 .blend and the r2 .blend
# (same render_shell.py --lods run: same cameras, lights, exposure, samples). Only arranges / labels PNGs and measures pixels:
#   whole image: |LOD1 - LOD0| for r1 and for r2 (max over RGB, 0..255)
#   seam region: pixels where r1 LOD1 differs from r1 LOD0 by > 8 (what dropping the groove geometry changed); inside it the mean
#                |LOD1 - LOD0| for r1 and r2, and the share of that difference r2 removes ("recovered")
#   determinism: r2 LOD0 against r1 LOD0 (the r2 build must rebuild LOD0 unchanged)
# Usage: python compose_r2.py <raw render dir> <out dir> <face-quality.json> <out stats json>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RAW, OUT, FQ, STATS = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); fq = json.load(open(FQ, encoding="utf-8"))["meshes"]
FONT = next((p for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf") if os.path.exists(p)), None)
def font(sz): return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()
def img(n): return np.asarray(Image.open(os.path.join(RAW, n + ".png")).convert("RGB")).astype(np.int16)
def lab(key, name): q = fq[key]; return "%s · %d 三角 · 细长>1000: %d · 微: %d" % (name, q["triangles"], q["aspectOver1000"], q["microTrianglesBelow001mm2"])
def board(name, title, cells, width=740):
    ims = [Image.open(os.path.join(RAW, f + ".png")).convert("RGB") for f, _ in cells]
    h = round(ims[0].size[1] * width / ims[0].size[0]); pad, top = 8, 64
    Bd = Image.new("RGB", (pad + len(ims) * (width + pad), top + h + pad), (22, 24, 28)); d = ImageDraw.Draw(Bd)
    d.text((pad + 4, 10), title, fill=(232, 234, 238), font=font(24))
    for i, (im, (_, lb)) in enumerate(zip(ims, cells)):
        x = pad + i * (width + pad); Bd.paste(im.resize((width, h), Image.LANCZOS), (x, top))
        d.rectangle((x, top, x + 12 + d.textlength(lb, font=font(16)) + 12, top + 28), fill=(22, 24, 28)); d.text((x + 10, top + 4), lb, fill=(255, 196, 92), font=font(16))
    Bd.save(os.path.join(OUT, name + ".png")); print("BOARD", name, Bd.size)
stats = {"metric": "max over RGB of |a - b| per pixel, 0..255; seam region = pixels where r1 LOD1 differs from r1 LOD0 by > 8", "cameras": {}}
CAMS = (("centre", "中段正面"), ("seat", "座椅眼点 (725, 0, 187) FOV 76°"), ("seatLeft", "同一眼点转头看左翼"), ("wingL34", "左翼正面 3/4 近景"))
for cam, t in CAMS:
    L0, L1a, L1b, L0b = img("beauty_%s_r1_LOD0" % cam), img("beauty_%s_r1_LOD1" % cam), img("beauty_%s_r2_LOD1" % cam), img("beauty_%s_r2_LOD0" % cam)
    da, db = np.abs(L1a - L0).max(2), np.abs(L1b - L0).max(2); roi = da > 8
    s = {"r1LOD1vsLOD0": {"mean": round(float(da.mean()), 4), "max": int(da.max()), "pixelsOver8": int(roi.sum())},
         "r2LOD1vsLOD0": {"mean": round(float(db.mean()), 4), "max": int(db.max()), "pixelsOver8": int((db > 8).sum())},
         "seamRegionPixels": int(roi.sum()), "r2LOD0vsr1LOD0Max": int(np.abs(L0b - L0).max())}
    if roi.any():
        s["seamRegion"] = {"r1MeanDiffToLOD0": round(float(da[roi].mean()), 3), "r2MeanDiffToLOD0": round(float(db[roi].mean()), 3),
                           "recoveredShare": round(1 - float(db[roi].mean()) / float(da[roi].mean()), 4)}
    stats["cameras"][cam] = s
    board("r2_lod1_seam_%s" % cam, "同机位同曝光 · %s · LOD0 与两种 LOD1" % t,
          [("beauty_%s_r1_LOD0" % cam, lab("r1_LOD0", "r1 LOD0")), ("beauty_%s_r1_LOD1" % cam, lab("r1_LOD1", "r1 LOD1（无分缝几何）")),
           ("beauty_%s_r2_LOD1" % cam, lab("r2_LOD1", "r2 LOD1（只留中段横缝）"))])
for cam in ("centre", "wingL34"):
    board("r2_wire_%s" % cam, "线框 · %s" % dict(CAMS)[cam], [("wire_%s_r1_LOD0" % cam, "r1 LOD0"), ("wire_%s_r1_LOD1" % cam, "r1 LOD1"), ("wire_%s_r2_LOD1" % cam, "r2 LOD1")])
L0, L1a, L1b = img("beauty_centre_r1_LOD0"), img("beauty_centre_r1_LOD1"), img("beauty_centre_r2_LOD1")     # x8 difference images for the centre camera
ims = [Image.fromarray(np.clip(np.abs(x - L0).max(2) * 8, 0, 255).astype(np.uint8)).convert("RGB") for x in (L1a, L1b)]
w, h = ims[0].size; Bd = Image.new("RGB", (w * 2 + 8, h), (0, 0, 0)); Bd.paste(ims[0], (0, 0)); Bd.paste(ims[1], (w + 8, 0)); Bd.resize(((w * 2 + 8) // 2, h // 2)).save(os.path.join(OUT, "r2_diff_x8_centre.png"))
json.dump(stats, open(STATS, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(json.dumps(stats["cameras"], ensure_ascii=False))
