# ART-GP-006D r5 (Claude): the hlslCustomNode code of data/material-recipe-r5.json transliterated line by line in float32 numpy and run
# on the 40 points of data/field-r5-test-vectors.json - catches slips in the snippet text itself (signs, constants, channel order).
# Usage: python check_hlsl_float32.py <lookup dir> <test vectors json> <out json>
import sys, os, json
import numpy as np
from PIL import Image
f32 = np.float32; LUTD, TV, OUTJ = sys.argv[1:4]
Bands = np.asarray(Image.open(os.path.join(LUTD, "T_QH_ParcelBands_LUT.png")).convert("RGBA"), np.float32) / f32(255); Rand = np.asarray(Image.open(os.path.join(LUTD, "T_QH_ParcelRandom_LUT.png")).convert("RGBA"), np.float32) / f32(255)
def load(T, x, y): return T[int(y), int(x)]                                                       # Texture2D.Load(int3(x, y, 0))
def frac(v): return v - np.floor(v)
def hlsl(Px, Py):
    Px, Py = f32(Px), f32(Py); ra = f32(2.6179939); cr, sr = np.cos(ra), np.sin(ra)
    xr = Px * cr + Py * sr; yr = -Px * sr + Py * cr
    psi = np.arctan2(yr, xr); theta = np.arctan2(Py, Px); r = np.sqrt(Px * Px + Py * Py)
    rc = np.clip(r, f32(0), f32(2047.999)); k = np.floor(rc)
    T = np.round(load(Bands, k, 0) * f32(255)); w = T[1]; L = f32(2) * T[3]; band = int(T[2])
    s = (T[0] + rc - k) / w; rho = k - T[0] + f32(.5) * w
    q = load(Rand, 255, band)
    a = psi * rho; Pw = f32(3.1) * L; Aw = f32(.06) * Pw * q[2]; arg = f32(6.2831853) * (a / Pw + q[1])
    t = (a + Aw * np.sin(arg)) / L + q[0]; seg = np.floor(t); f = t - seg
    dtda = (f32(1) + Aw * f32(6.2831853) / Pw * np.cos(arg)) / L
    edge = min(min(s, f32(1) - s) * w, min(f, f32(1) - f) / dtda * r / max(rho, f32(1e-6)))
    col = seg - f32(255) * np.floor(seg / f32(255)); pr = load(Rand, col, band)
    alpha = (pr[2] - f32(.5)) * f32(.13962634) + (f32(1.5707963) if pr[1] > .72 else f32(0))
    u0 = a + f32(8) * frac(f32(7.31) * pr[3]); v0 = -r + f32(8) * pr[3]; ca, sa = np.cos(alpha), np.sin(alpha)
    u = ca * u0 + sa * v0; v = ca * v0 - sa * u0
    return {"fieldUVUnreal": [u / 8, -v / 8], "Phi": theta + f32(1.5707963) + alpha, "edge": edge, "crop": pr[0], "band": band, "seg": int(seg)}
TVJ = json.load(open(TV, encoding="utf-8")); worst = {"uv": 0.0, "phiDeg": 0.0, "edgeM": 0.0}; mism = []
for p in TVJ["points"]:
    h = hlsl(*p["siteM"]); du = max(abs(float(h["fieldUVUnreal"][i]) - p["fieldUVUnreal"][i]) for i in range(2))
    dphi = abs((float(np.degrees(h["Phi"])) - p["rowFramePhiDeg"] + 180) % 360 - 180); de = abs(float(h["edge"]) - p["edgeDistanceM"])
    worst = {"uv": max(worst["uv"], du), "phiDeg": max(worst["phiDeg"], dphi), "edgeM": max(worst["edgeM"], de)}
    if h["band"] != p["bandId"] or h["seg"] != p["parcelIndex"] or abs(float(h["crop"]) - p["cropRandom"]) > 1e-6: mism.append(p["siteM"])
res = {"points": len(TVJ["points"]), "parcelMismatches": mism, "worstAbsDiff": {k: round(v, 7) for k, v in worst.items()}}
res["passed"] = not mism and worst["uv"] < 1e-3 and worst["phiDeg"] < .01 and worst["edgeM"] < 1e-3
json.dump(res, open(OUTJ, "w", encoding="utf-8"), indent=1); print("HLSL_CHECK", json.dumps(res))
