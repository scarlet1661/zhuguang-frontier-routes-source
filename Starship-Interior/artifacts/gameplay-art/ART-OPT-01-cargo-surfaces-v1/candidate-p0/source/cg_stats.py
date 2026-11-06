# ART-OPT-01 cargo surfaces (Claude): role-mask statistics of the CPU stills. Masks from cg_render.py (shell red, rim green, strap blue, label
# white, other case parts yellow), eroded 1 px so no edge pixel mixes two roles. Per role and variant: display luminance (Rec.709 on the
# sRGB-decoded 8-bit still) median, p10, p90, and the median local contrast (|pixel - 5x5 mean|, a measure of visible surface variation).
# Shell / rim separation = |median rim - median shell| / median shell. Labels: mean absolute difference to the original inside the label mask
# (labels must not change). Usage: python cg_stats.py <stills dir> <height> <variants,comma> <out json>
import sys, json
import numpy as np
from PIL import Image
D, HGT, VS, OUT = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4]
def lin(a): a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def Y(path): a = lin(np.asarray(Image.open(path).convert("RGB"), float)); return a @ [0.2126, 0.7152, 0.0722]
mk = np.asarray(Image.open("%s/mask_%s.png" % (D, HGT)).convert("RGB")).astype(int)
def role(rgb):
    m = np.all(np.abs(mk - np.array(rgb) * 255) < 40, -1); e = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): e &= np.roll(m, (dy, dx), (0, 1))
    return e
R = {"shell": role((1, 0, 0)), "rim": role((0, 1, 0)), "strap": role((0, 0, 1)), "label": role((1, 1, 1))}
def local_contrast(y):
    k = np.ones((5, 5)) / 25.0; pad = np.pad(y, 2, mode="edge"); mean = sum(pad[i:i + y.shape[0], j:j + y.shape[1]] * k[i, j] for i in range(5) for j in range(5))
    return np.abs(y - mean)
res = {"height": int(HGT), "pixels": {k: int(v.sum()) for k, v in R.items()}, "variants": {}}
base = None
for v in VS:
    y = Y("%s/%s_%s.png" % (D, v, HGT)); lc = local_contrast(y); out = {}
    for k, m in R.items():
        if k == "label" or m.sum() == 0: continue
        vals = y[m]; out[k] = {"median": round(float(np.median(vals)), 4), "p10": round(float(np.percentile(vals, 10)), 4), "p90": round(float(np.percentile(vals, 90)), 4),
                               "localContrastMedian": round(float(np.median(lc[m])), 5)}
    if "shell" in out and "rim" in out: out["shellRimSeparation"] = round(abs(out["rim"]["median"] - out["shell"]["median"]) / out["shell"]["median"], 3)
    if base is None: base = y
    out["labelMeanAbsDiffToFirst"] = round(float(np.abs(y[R["label"]] - base[R["label"]]).mean()), 5) if R["label"].sum() else None
    res["variants"][v] = out
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1); print(json.dumps(res, indent=1))
