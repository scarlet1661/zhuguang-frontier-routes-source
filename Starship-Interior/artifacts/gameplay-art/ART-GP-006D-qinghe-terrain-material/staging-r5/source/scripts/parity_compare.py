# ART-GP-006D r5 (Claude): compare the Blender debug render of parity_r5.py with field_r5_reference.py at the same pixel centres.
# Pixels within 0.05 m of a parcel edge are counted separately (float32 vs float64 can put them in the neighbouring parcel).
# Usage: python parity_compare.py <render png> <lut dir> <cx> <cy> <width m> <out json>
import sys, os, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import field_r5_reference as R
png, lutd, cx, cy, wd, outj = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
img = np.load(png[:-4] + ".npy").astype(np.float64); n = img.shape[0]                           # written by parity_r5.py from the 16-bit PNG
k = (np.arange(n) + .5) / n; X, Y = np.meshgrid(cx - wd / 2 + k * wd, cy + wd / 2 - k * wd)
c = R.contour(X, Y, R.load_luts(os.path.join(lutd, "T_QH_ParcelBands_LUT.png"), os.path.join(lutd, "T_QH_ParcelRandom_LUT.png")))
ref = np.dstack([c["crop"], np.minimum(c["edgeM"] / 4, 1), (c["PhiRad"] / (2 * np.pi)) % 1]); near = c["edgeM"] < .05; inner = ~near
dc = np.abs(img[..., 0] - ref[..., 0]); de = np.abs(img[..., 1] - ref[..., 1]) * 4; dp = np.abs(img[..., 2] - ref[..., 2]); dp = np.minimum(dp, 1 - dp) * 360
res = {"render": os.path.basename(png), "windowSiteM": [cx, cy, wd], "pixels": int(n * n), "pixelsNearEdge(<0.05 m)": int(near.sum()),
       "cropRandomMatch(|d|<0.5/255)": round(float((dc[inner] < .5 / 255).mean()), 6), "edgeDistanceAbsErrM_p50_p99_max": [round(float(np.percentile(de[inner], q)), 5) for q in (50, 99)] + [round(float(de[inner].max()), 5)],
       "rowFrameAngleErrDeg_p50_p99_max": [round(float(np.percentile(dp[inner], q)), 5) for q in (50, 99)] + [round(float(dp[inner].max()), 5)],
       "parcelsInWindow": int(len(np.unique(c["band"] * 100000 + c["seg"]))), "radialShareOfPixels": round(float(c["radial"].mean()), 3)}
res["passed"] = res["cropRandomMatch(|d|<0.5/255)"] > .999 and res["edgeDistanceAbsErrM_p50_p99_max"][1] < .01 and res["rowFrameAngleErrDeg_p50_p99_max"][1] < .05
json.dump(res, open(outj, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("PARITY", json.dumps(res, ensure_ascii=False))
