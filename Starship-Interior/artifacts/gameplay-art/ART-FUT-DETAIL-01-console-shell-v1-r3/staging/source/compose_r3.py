# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude): before / after boards from Cycles CPU renders of the frozen r1 and r2 .blend and the r3
# .blend (one render_shell.py --lods <tag> --sites run each: same cameras, lights, exposure, samples). Only arranges / labels PNGs and measures:
#   LOD0: r3 against r1 (the runtime LOD0 so far); LOD1: r3 against r2 (the accepted 734-triangle candidate); max over RGB of |a - b|, 0..255
#   centre seam kept: seam region = pixels where r1 LOD1 differs from r1 LOD0 by > 8 (as in r2); share of that difference r3 LOD1 removes
#   determinism: this run's r2 LOD1 renders against the delivered r2 raw renders (same script, same scene)
# Usage: python compose_r3.py <r1 renders> <r2 renders> <r3 renders> <r2 delivered raw dir> <out dir> <face-quality.json> <out stats json>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R1, R2, R3, R2RAW, OUT, FQ, STATS = sys.argv[1:8]; os.makedirs(OUT, exist_ok=True); fq = json.load(open(FQ, encoding="utf-8"))["meshes"]
DIRS = {"r1": R1, "r2": R2, "r3": R3}
FONT = next((p for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf") if os.path.exists(p)), None)
def font(sz): return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()
def path(n): return os.path.join(DIRS[n.split("_")[-2]], n + ".png")
def img(n): return np.asarray(Image.open(path(n)).convert("RGB")).astype(np.int16)
def lab(key, name): q = fq[key]; return "%s · %d 三角 · 微面 %d · 细长>1000 %d" % (name, q["triangles"], q["microTrianglesBelow001mm2"], q["aspectOver1000"])
def diff_im(a, b): return Image.fromarray(np.clip(np.abs(img(a) - img(b)).max(2) * 8, 0, 255).astype(np.uint8)).convert("RGB")
def board(name, title, rows, width=560):
    rows = [[(Image.open(path(c)).convert("RGB") if isinstance(c, str) else c, lb) for c, lb in r] for r in rows]
    h = round(rows[0][0][0].size[1] * width / rows[0][0][0].size[0]); pad, top = 8, 56; nc = max(len(r) for r in rows)
    Bd = Image.new("RGB", (pad + nc * (width + pad), top + len(rows) * (h + pad)), (22, 24, 28)); d = ImageDraw.Draw(Bd)
    d.text((pad + 4, 10), title, fill=(232, 234, 238), font=font(22))
    for j, r in enumerate(rows):
        for i, (im, lb) in enumerate(r):
            x, y = pad + i * (width + pad), top + j * (h + pad); Bd.paste(im.resize((width, h), Image.LANCZOS), (x, y))
            d.rectangle((x, y, x + 20 + d.textlength(lb, font=font(14)), y + 24), fill=(22, 24, 28)); d.text((x + 8, y + 3), lb, fill=(255, 196, 92), font=font(14))
    Bd.save(os.path.join(OUT, name + ".png")); print("BOARD", name, Bd.size)
def cmp(a, b):
    d = np.abs(img(a) - img(b)).max(2); return {"mean": round(float(d.mean()), 5), "max": int(d.max()), "pixelsOver2": int((d > 2).sum()), "pixelsOver8": int((d > 8).sum())}
CAMS = (("centre", "中段正面"), ("seat", "座椅眼点 (725, 0, 187) FOV 76°"), ("seatLeft", "同一眼点转头看左翼"), ("wingL34", "左翼正面 3/4 近景"),
        ("site_corner_y-182", "修补点①：LOD0 原面233/976 角（约 842, -182, 101.8），3 cm 近景 10°"), ("site_cut_x878.5", "修补点②：LOD0 原面573 / LOD1 原面294（约 878.5, 65.05, 94.0），3 cm 近景 10°"))
stats = {"metric": "max over RGB of |a - b| per pixel, 0..255", "cameras": {}}
for cam, t in CAMS:
    s = {"lod0_r3_vs_r1": cmp("beauty_%s_r3_LOD0" % cam, "beauty_%s_r1_LOD0" % cam), "lod1_r3_vs_r2": cmp("beauty_%s_r3_LOD1" % cam, "beauty_%s_r2_LOD1" % cam)}
    raw = os.path.join(R2RAW, "beauty_%s_r2_LOD1.png" % cam)
    if os.path.exists(raw): s["r2LOD1RerenderVsDeliveredMax"] = int(np.abs(img("beauty_%s_r2_LOD1" % cam) - np.asarray(Image.open(raw).convert("RGB")).astype(np.int16)).max())
    if not cam.startswith("site"):
        L0, L1a, L1c = img("beauty_%s_r1_LOD0" % cam), img("beauty_%s_r1_LOD1" % cam), img("beauty_%s_r3_LOD1" % cam); L0c = img("beauty_%s_r3_LOD0" % cam)
        da, dc = np.abs(L1a - L0).max(2), np.abs(L1c - L0c).max(2); roi = da > 8
        if roi.any(): s["centreSeamKept"] = {"seamRegionPixels": int(roi.sum()), "r1LOD1MeanDiffToLOD0": round(float(da[roi].mean()), 3),
                                             "r3LOD1MeanDiffToLOD0": round(float(dc[roi].mean()), 3), "recoveredShare": round(1 - float(dc[roi].mean()) / float(da[roi].mean()), 4)}
    stats["cameras"][cam] = s
    board("r3_%s" % cam, "同机位同曝光 · %s · 上：LOD0 r1→r3　下：LOD1 r2→r3（差异 ×8）" % t,
          [[("beauty_%s_r1_LOD0" % cam, lab("r1_LOD0", "r1 LOD0（运行引用）")), ("beauty_%s_r3_LOD0" % cam, lab("r3_LOD0", "r3 LOD0")),
            (diff_im("beauty_%s_r3_LOD0" % cam, "beauty_%s_r1_LOD0" % cam), "|r3 − r1| ×8")],
           [("beauty_%s_r2_LOD1" % cam, lab("r2_LOD1", "r2 LOD1（734 面候选）")), ("beauty_%s_r3_LOD1" % cam, lab("r3_LOD1", "r3 LOD1")),
            (diff_im("beauty_%s_r3_LOD1" % cam, "beauty_%s_r2_LOD1" % cam), "|r3 − r2| ×8")]])
for cam, t in CAMS[4:]:
    for mode, mt in (("wire", "线框"), ("normal", "着色法线（0.5 + 0.5n）")):
        board("r3_%s_%s" % (mode, cam), "%s · %s" % (mt, t),
              [[("%s_%s_r1_LOD0" % (mode, cam), "r1 LOD0"), ("%s_%s_r3_LOD0" % (mode, cam), "r3 LOD0"), (diff_im("%s_%s_r3_LOD0" % (mode, cam), "%s_%s_r1_LOD0" % (mode, cam)), "|r3 − r1| ×8")],
               [("%s_%s_r2_LOD1" % (mode, cam), "r2 LOD1"), ("%s_%s_r3_LOD1" % (mode, cam), "r3 LOD1"), (diff_im("%s_%s_r3_LOD1" % (mode, cam), "%s_%s_r2_LOD1" % (mode, cam)), "|r3 − r2| ×8")]])
        stats["cameras"][cam]["%s_lod0_r3_vs_r1" % mode] = cmp("%s_%s_r3_LOD0" % (mode, cam), "%s_%s_r1_LOD0" % (mode, cam))
        stats["cameras"][cam]["%s_lod1_r3_vs_r2" % mode] = cmp("%s_%s_r3_LOD1" % (mode, cam), "%s_%s_r2_LOD1" % (mode, cam))
json.dump(stats, open(STATS, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(json.dumps(stats["cameras"], ensure_ascii=False))
