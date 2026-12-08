# ART-FUT-DETAIL-01 console-shell-v1-r1 (Claude): before / after boards from the Cycles CPU renders of the frozen v1 .blend and the r1 .blend
# (same render_shell.py --lods run: same cameras, lights, exposure, samples). Only arranges and labels the PNGs, and measures the per-pixel
# difference v1 -> r1 for each pair (mean / 99th percentile / max of |delta| over RGB, 0..255) plus an x8 difference image for LOD0 beauty.
# Usage: python compose_r1.py <raw render dir> <out dir> <build-report.json> <face-quality.json> <out stats json>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RAW, OUT, BR, FQ, STATS = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
lods = json.load(open(BR, encoding="utf-8"))["lods"]; fq = json.load(open(FQ, encoding="utf-8"))["meshes"]
FONT = next((p for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf") if os.path.exists(p)), None)
def font(sz): return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()
def lab(k, ver): q = fq["%s_%s" % (ver, k)]; return "%s %s · %d 三角 · 细长>1000: %d · 微<0.01mm²: %d" % (ver, k, q["triangles"], q["aspectOver1000"], q["microTrianglesBelow001mm2"])
def board(name, title, cells, width=560):
    ims = [Image.open(os.path.join(RAW, f + ".png")).convert("RGB") for f, _ in cells]
    h = round(ims[0].size[1] * width / ims[0].size[0]); pad, top = 8, 64
    Bd = Image.new("RGB", (pad + len(ims) * (width + pad), top + h + pad), (22, 24, 28)); d = ImageDraw.Draw(Bd)
    d.text((pad + 4, 10), title, fill=(232, 234, 238), font=font(24))
    for i, (im, (_, lb)) in enumerate(zip(ims, cells)):
        x = pad + i * (width + pad); Bd.paste(im.resize((width, h), Image.LANCZOS), (x, top))
        d.rectangle((x, top, x + 12 + d.textlength(lb, font=font(15)) + 12, top + 26), fill=(22, 24, 28)); d.text((x + 10, top + 4), lb, fill=(255, 196, 92), font=font(15))
    Bd.save(os.path.join(OUT, name + ".png")); print("BOARD", name, Bd.size)
stats = {"metric": "per-pixel |r1 - v1| over RGB of the same render (0..255)", "pairs": {}}
def diff(a, b, key):
    A = np.asarray(Image.open(os.path.join(RAW, a + ".png")).convert("RGB")).astype(np.int16); Bm = np.asarray(Image.open(os.path.join(RAW, b + ".png")).convert("RGB")).astype(np.int16)
    D = np.abs(A - Bm).max(2); stats["pairs"][key] = {"mean": round(float(D.mean()), 3), "p99": int(np.percentile(D, 99)), "max": int(D.max()), "pixelsOver8": int((D > 8).sum()), "pixels": int(D.size)}
    return D
CAMS = (("seat", "座椅眼点 (725, 0, 187) FOV 76°"), ("seatLeft", "同一眼点转头看左翼"), ("wingL34", "左翼正面 3/4 近景"), ("centre", "中段正面与过渡坡"))
for cam, t in CAMS:
    board("r1_compare_%s" % cam, "同机位同曝光 · %s · 左两张 LOD0、右两张 LOD1（v1 → r1）" % t,
          [("beauty_%s_v1_LOD0" % cam, lab("LOD0", "v1")), ("beauty_%s_r1_LOD0" % cam, lab("LOD0", "r1")), ("beauty_%s_v1_LOD1" % cam, lab("LOD1", "v1")), ("beauty_%s_r1_LOD1" % cam, lab("LOD1", "r1"))])
    for k in ("LOD0", "LOD1"): diff("beauty_%s_v1_%s" % (cam, k), "beauty_%s_r1_%s" % (cam, k), "beauty_%s_%s" % (cam, k))
for cam, t in (("wingL34", "左翼正面 3/4"), ("centre", "中段正面")):
    board("r1_wire_%s" % cam, "线框 · %s · v1 → r1" % t, [("wire_%s_v1_LOD0" % cam, lab("LOD0", "v1")), ("wire_%s_r1_LOD0" % cam, lab("LOD0", "r1")),
                                                          ("wire_%s_v1_LOD1" % cam, lab("LOD1", "v1")), ("wire_%s_r1_LOD1" % cam, lab("LOD1", "r1"))])
board("r1_normal_wingL34", "法线通道（世界空间，含 B 法线贴图）· 左翼正面 3/4 · v1 → r1",
      [("normal_wingL34_v1_LOD0", "v1 LOD0"), ("normal_wingL34_r1_LOD0", "r1 LOD0"), ("normal_wingL34_v1_LOD1", "v1 LOD1"), ("normal_wingL34_r1_LOD1", "r1 LOD1")])
for k in ("LOD0", "LOD1"): diff("normal_wingL34_v1_%s" % k, "normal_wingL34_r1_%s" % k, "normal_wingL34_%s" % k)
for cam, _ in CAMS:                                       # x8 difference image, LOD0 and LOD1 side by side
    ims = [Image.fromarray(np.clip(diff("beauty_%s_v1_%s" % (cam, k), "beauty_%s_r1_%s" % (cam, k), "beauty_%s_%s" % (cam, k)) * 8, 0, 255).astype(np.uint8)).convert("RGB") for k in ("LOD0", "LOD1")]
    w, h = ims[0].size; Bd = Image.new("RGB", (w * 2 + 8, h), (0, 0, 0)); Bd.paste(ims[0], (0, 0)); Bd.paste(ims[1], (w + 8, 0)); Bd.resize(((w * 2 + 8) // 2, h // 2)).save(os.path.join(OUT, "r1_diff_x8_%s.png" % cam))
json.dump(stats, open(STATS, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(json.dumps(stats["pairs"], ensure_ascii=False))
