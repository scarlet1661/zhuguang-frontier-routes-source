# ART-GP-006D r5 (Claude, MAIN-181): 512 px CPU checks of the r5 field variant BEFORE any Blender material or render - one sheet per process
# (run by run_textures_sequential.py r5, fail-stop), each process capped (capjob.py) and reporting its peaks. numpy + PIL only.
#   layout     2 km top view of the rise sector: r1 parcels (240 m tile) | candidate B contour parcels, weighted by the terrain's field weight G
#   rows       300 m top view: crop-row direction (hue + hatch) r1 | B
#   albedo120  120 m top view at walking distance (no fade), field albedo r1 | B, 2 x 2 supersampled
#   oblique    flat-ground perspective at 45 m height looking ~200 m out (FOV 35 deg), ONE sample per pixel (worst case, no mip / AA):
#              r1 | r1 with 16 samples (reference) | A | B
#   curves     fade / edge-band curves against camera distance
#   vectors    test vectors for Codex: site points -> every intermediate value of candidate B (data/field-r5-test-vectors.json)
# The terrain field weight G is recomputed with the ART-GP-006C formulas (H, terrain_colours; copied below, read-only use).
# Usage: python field_r5_sheets.py --sheet <name> --lut-dir <dir> --r1 <006D staging> --font <ttf> --out <dir> --stats <json> --cap-gb <GB>
import sys, os, json, math, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capjob
ap = argparse.ArgumentParser()
for a in ("--sheet", "--lut-dir", "--r1", "--font", "--out", "--stats"): ap.add_argument(a, required=True)
ap.add_argument("--cap-gb", type=float, default=2.0); ap.add_argument("--allow-uncapped", action="store_true"); A = ap.parse_args()
CAPPED = capjob.apply_cap(A.cap_gb, A.allow_uncapped)                                        # before numpy allocates anything
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import field_r5_reference as R
t0 = time.time(); F = lambda s: ImageFont.truetype(A.font, s); os.makedirs(A.out, exist_ok=True); OUTF = []
LUTS = R.load_luts(os.path.join(A.lut_dir, "T_QH_ParcelBands_LUT.png"), os.path.join(A.lut_dir, "T_QH_ParcelRandom_LUT.png"))
TX = os.path.join(A.r1, "textures")
def tex(name): return np.asarray(Image.open(os.path.join(TX, name)).convert("RGB"), np.float64)
# ---------------------------------------------------------------- ART-GP-006C terrain (H, field weight G), copied for read-only use
PAD_Z = -2.12; RISE_AZ, DROP_AZ = math.radians(150), math.radians(5)
def vnoise(x, y, seed, scale):
    r = np.random.default_rng(seed).random((257, 257)); r[256, :] = r[0, :]; r[:, 256] = r[:, 0]
    X, Y = x / scale, y / scale; xi, yi = np.floor(X).astype(int), np.floor(Y).astype(int)
    fx, fy = X - xi, Y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); xi %= 256; yi %= 256
    a_, b_, c_, d_ = r[xi, yi], r[xi + 1, yi], r[xi, yi + 1], r[xi + 1, yi + 1]
    return (a_ * (1 - fx) + b_ * fx) * (1 - fy) + (c_ * (1 - fx) + d_ * fx) * fy
def fbm(x, y, seed, scale, octv=5):
    s, amp, tot = 0, 1, 0
    for o in range(octv): s = s + amp * vnoise(x, y, seed + o, scale / 2 ** o); tot += amp; amp *= .5
    return s / tot
sstep = R.sstep
def H(X, Y):
    r = np.hypot(X, Y); th = np.arctan2(Y, X); wr = sstep(.05, .55, np.cos(th - RISE_AZ)); wd = sstep(.05, .55, np.cos(th - DROP_AZ))
    terr = 12 * sstep(302, 306, r) + 22 * sstep(560, 590, r) + 34 * sstep(830, 865, r) + 2.5 * sstep(306, 560, r) + 4 * sstep(590, 830, r) + 6 * sstep(865, 1250, r)
    terr = terr + 300 * sstep(1300, 3200, r) ** 1.3 * (.75 + .5 * fbm(X, Y, 3, 1400)); cx = 1050 + 160 * np.sin(Y / 420.0)
    valley = -95 * sstep(300, 430, r) + 380 * sstep(2300, 4400, r) * (.6 + .4 * fbm(X, Y, 9, 1800)) - 9 * np.exp(-((X - cx) / 38.0) ** 2)
    z = PAD_Z + wr * terr + wd * valley + (1 - wr) * (1 - wd) * 30 * sstep(300, 1500, r) * fbm(X, Y, 13, 700)
    z = z + 1.5 * (fbm(X, Y, 11, 260) - .5) * sstep(320, 600, r) * (1 - .8 * wr * sstep(306, 320, r)); ridge = 1 - np.abs(2 * fbm(X, Y, 21, 3800) - 1)
    z = z + 560 * sstep(4400, 5200, r) + 1500 * sstep(4800, 8500, r) * ridge ** 1.4; return np.where(r < 260, PAD_Z, z)
def weights(X, Y, ax, ay):
    Z = H(X, Y); gy, gx = np.gradient(Z, ay, ax); slope = 1 - 1 / np.sqrt(1 + gx * gx + gy * gy); r = np.hypot(X, Y); th = np.arctan2(Y, X)
    wr = sstep(.05, .55, np.cos(th - RISE_AZ)); Rw = sstep(.06, .35, slope); G = wr * (1 - Rw) * sstep(306, 330, r) * (1 - sstep(1250, 1600, r)); return Rw, G
def grid(cx, cy, width, n, ss=1):
    k = (np.arange(n * ss) + .5) / (n * ss); ax = cx - width / 2 + k * width; ay = cy + width / 2 - k * width; X, Y = np.meshgrid(ax, ay); return X, Y, ax, ay
def down(a, ss): return a.reshape(a.shape[0] // ss, ss, a.shape[1] // ss, ss, *a.shape[2:]).mean((1, 3)) if ss > 1 else a
def srgb8(lin): c = np.clip(lin, 0, 1); return (np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)
def label(im, text, xy=(8, 6)):
    d = ImageDraw.Draw(im); d.rectangle((xy[0] - 4, xy[1] - 2, xy[0] + d.textlength(text, font=F(15)) + 4, xy[1] + 22), fill=(20, 24, 28)); d.text(xy, text, font=F(15), fill=(235, 238, 240))
def sheet(panels, title, name):
    W = sum(p.width for p, _ in panels) + 12 * (len(panels) + 1); Hh = max(p.height for p, _ in panels) + 70; im = Image.new("RGB", (W, Hh), (246, 246, 242)); d = ImageDraw.Draw(im)
    d.text((12, 10), title, font=F(17), fill=(20, 30, 34)); x = 12
    for p, t in panels: im.paste(p, (x, 46)); label(im, t, (x + 8, 52)); x += p.width + 12
    p_ = os.path.join(A.out, name); im.save(p_); OUTF.append(name)
FIELD = R.to_lin(tex("T_QH_Field_BC_2k.png") / 255.0); FMEAN = FIELD.reshape(-1, 3).mean(0); PARCEL = tex("T_QH_FieldParcel_2k.png")
BASEMEAN = R.to_lin(tex("T_QH_Base_BC_2k.png") / 255.0).reshape(-1, 3).mean(0); ROCKMEAN = R.to_lin(tex("T_QH_Rock_BC_2k.png") / 255.0).reshape(-1, 3).mean(0)
NOTE = {}
if A.sheet == "layout":
    X, Y, ax, ay = grid(-779.0, 450.0, 2000.0, 512); Rw, G = weights(X, Y, ax, ay); pans = []
    for v in ("A", "B"):                                                                       # (first sheet showed r1 unfaded: its row aliasing hid the layout)
        bc, par = R.field_albedo(X, Y, np.full(X.shape, 1200.0), v, FIELD, FMEAN, LUTS, PARCEL)   # map scale: rows faded, edges widened
        lin = BASEMEAN * (1 - G[..., None]) * (1 - Rw[..., None]) + ROCKMEAN * Rw[..., None] + bc * G[..., None] * (1 - Rw[..., None]); pans.append((Image.fromarray(srgb8(lin * 1.6)), {"A": "A = r1 田块布局（240 m 平铺）+ 淡出", "B": "候选 B：沿台地等高线"}[v]))
    sheet(pans, "512 px 核对 · 2 km 俯视 · 田块布局 × 地形耕地权重 G（起伏方位 150°，中心 r = 900 m）", "r5-512-layout.png")
elif A.sheet == "rows":
    X, Y, ax, ay = grid(-390.0, 225.0, 300.0, 512); Rw, G = weights(X, Y, ax, ay); pans = []
    for v in ("old", "B"):
        par = R.contour(X, Y, LUTS) if v == "B" else R.old_parcels(X, Y, PARCEL); ang = (np.degrees(par["PhiRad"]) % 180) / 180
        hue = np.stack([.55 + .35 * np.cos(2 * np.pi * ang), .55 + .35 * np.cos(2 * np.pi * (ang - 1 / 3)), .55 + .35 * np.cos(2 * np.pi * (ang - 2 / 3))], -1)
        e = (par["edgeM"] < 1.2)[..., None]; img = np.where(e, .15, hue) * (.35 + .65 * G[..., None]); im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for i in range(8, 512, 16):
            for j in range(8, 512, 16):
                if G[i, j] < .3: continue
                ph = par["PhiRad"][i, j]; dx, dy = 6 * math.cos(ph), -6 * math.sin(ph); d.line((j - dx, i - dy, j + dx, i + dy), fill=(20, 24, 28), width=1)
        pans.append((im, {"old": "r1：所有作物行同一方向（沿 +X）", "B": "候选 B：顺等高线 / 约 28 % 径向，±4°"}[v]))
    sheet(pans, "512 px 核对 · 300 m 俯视 · 作物行方向（色相 = 行向角，短线 = 行向）", "r5-512-rows.png")
elif A.sheet == "albedo120":
    X, Y, ax, ay = grid(-390.0, 225.0, 120.0, 512, ss=2); pans = []
    for v in ("old", "B"):
        bc, _ = R.field_albedo(X, Y, np.full(X.shape, 30.0), v, FIELD, FMEAN, LUTS, PARCEL); pans.append((Image.fromarray(srgb8(down(bc, 2) * 1.6)), {"old": "r1", "B": "候选 B（步行距离不淡出）"}[v]))
    sheet(pans, "512 px 核对 · 120 m 俯视 · 耕地反照率（相机距离按 30 m 计，不淡出；2 × 2 超采样）", "r5-512-albedo120.png")
elif A.sheet == "oblique":
    Wd, Hd, fov = 512, 288, 35.0; cam = np.array([-180.0, 90.0, 45.0]); tgt = np.array([-350.7, 202.5, 0.0]); fw = (tgt - cam) / np.linalg.norm(tgt - cam)
    rt = np.cross(fw, [0, 0, 1.0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); tf = math.tan(math.radians(fov) / 2)
    def hit(ox, oy):
        px = (np.arange(Wd)[None, :] + ox) / Wd * 2 - 1; py = 1 - (np.arange(Hd)[:, None] + oy) / Hd * 2
        dirs = fw[None, None, :] + rt[None, None, :] * (px * tf)[..., None] + up[None, None, :] * (py * tf * Hd / Wd)[..., None]
        tt = -cam[2] / np.minimum(dirs[..., 2], -1e-6); return cam + dirs * tt[..., None], dirs[..., 2] < -1e-3
    P0, _ = hit(.5, .5); FP = np.maximum(np.linalg.norm((hit(1.5, .5)[0] - P0)[..., :2], axis=-1), np.linalg.norm((hit(.5, 1.5)[0] - P0)[..., :2], axis=-1))   # metres per pixel, worst axis
    def render(v, ss, foot=False):
        k = (np.arange(ss) + .5) / ss; acc = np.zeros((Hd, Wd, 3))
        for sx in k:
            for sy in k:
                P, sky = hit(sx, sy); dist = np.linalg.norm(P - cam, axis=-1)
                bc, _ = R.field_albedo(P[..., 0], P[..., 1], dist, "old" if v.startswith("old") else v, FIELD, FMEAN, LUTS, PARCEL, FP if foot else None); acc += np.where(sky[..., None], bc, .4)
        return acc / ss / ss
    pans = [(Image.fromarray(srgb8(render(v, ss, ft) * 1.6)), t) for v, ss, ft, t in (("old", 1, False, "r1 · 每像素 1 采样"), ("old16", 4, False, "r1 · 16 采样（参考）"), ("A", 1, False, "A 距离淡出 · 1 采样"),
                                                                                  ("B", 1, False, "B 距离淡出 · 1 采样"), ("A", 1, True, "A + 像素足迹项 · 1 采样"), ("B", 1, True, "B + 像素足迹项 · 1 采样"))]
    W_ = 3 * (Wd + 12) + 12; im = Image.new("RGB", (W_, 2 * (Hd + 12) + 58), (246, 246, 242)); d = ImageDraw.Draw(im)
    d.text((12, 10), "512 px 核对 · 平地透视，高 45 m、看向约 200 m（与 r4 温室斜视同机位）；每像素 1 采样 = 无 mip / 抗锯齿的最坏情况；足迹项只能在 Unreal 用（Cycles 无屏幕导数）", font=F(15), fill=(20, 30, 34))
    for i, (p, t) in enumerate(pans): x, y = 12 + (i % 3) * (Wd + 12), 46 + (i // 3) * (Hd + 12); im.paste(p, (x, y)); label(im, t, (x + 8, y + 6))
    im.save(os.path.join(A.out, "r5-512-oblique.png")); OUTF.append("r5-512-oblique.png"); NOTE["footprintMetresPerPxRange"] = [round(float(FP.min()), 4), round(float(FP.max()), 4)]
elif A.sheet == "curves":
    W_, H_ = 900, 360; im = Image.new("RGB", (W_, H_), (246, 246, 242)); d = ImageDraw.Draw(im); x0, y0, xs, ys = 70, 300, 800 / 2000, 240
    d.line((x0, y0, x0 + 800, y0), fill=(60, 60, 60)); d.line((x0, y0, x0, y0 - 250), fill=(60, 60, 60))
    for m in range(0, 2001, 250): d.line((x0 + m * xs, y0, x0 + m * xs, y0 + 5), fill=(60, 60, 60)); d.text((x0 + m * xs - 14, y0 + 8), "%d m" % m, font=F(12), fill=(40, 40, 40))
    dd = np.linspace(0, 2000, 801); fd, kE, st = R.fade(dd)
    for vals, col, t, yy in ((fd, (40, 110, 180), "作物行淡出 fade（60 → 200 m）", 20), (st / R.P5["edgeStrength"], (190, 110, 30), "边带强度 / 0.85 = 1 / kE（150 m 起）", 42),
                             (np.minimum(kE * R.P5["edgeBandM"][1], 8) / 8, (120, 60, 150), "边带外缘宽度 0.56·kE m（/8 m 显示）", 64)):
        d.line([(x0 + a * xs, y0 - b * ys) for a, b in zip(dd, vals)], fill=col, width=3); d.text((x0 + 520, yy), t, font=F(13), fill=col)
    d.text((10, 10), "距离曲线（相机距离，米）", font=F(15), fill=(20, 30, 34)); p_ = os.path.join(A.out, "r5-curves.png"); im.save(p_); OUTF.append("r5-curves.png")
elif A.sheet == "vectors":
    rows = []                                                                                 # (first set used whole-metre radii: 5 points sat exactly on
    for rr in (320.37, 380.61, 452.53, 600.29, 705.43, 900.71, 1100.53, 1310.48):              #  band edges, where float32 may pick either band)
        for az0 in (100.0, 128.0, 150.0, 171.0, 203.0):
            az = az0
            while True:                                                                       # keep every test point >= 5 cm inside its parcel
                x, y = rr * math.cos(math.radians(az)), rr * math.sin(math.radians(az)); c = R.contour(np.array([x]), np.array([y]), LUTS)
                if c["edgeM"][0] >= .05: break
                az += .37
            g = {k: (v[0].item() if hasattr(v[0], "item") else v[0]) for k, v in c.items()}
            rows.append({"siteM": [round(x, 4), round(y, 4)], "ueLocalCm": [round(100 * y, 2), round(100 * x, 2)], "bandId": int(g["band"]), "sAcrossBand": round(g["s"], 6), "bandMidRadiusM": round(g["rho"], 4),
                         "parcelIndex": int(g["seg"]), "fAlongParcel": round(g["f"], 6), "edgeDistanceM": round(g["edgeM"], 5), "cropRandom": round(g["crop"], 6), "radialRows": bool(g["radial"]),
                         "rowFrameAlphaDeg": round(math.degrees(g["alphaRad"]), 5), "rowFramePhiDeg": round(math.degrees(g["PhiRad"]), 5), "rowCoordsM": [round(g["u"], 4), round(g["v"], 4)],
                         "fieldUVBlender": [round(g["u"] / 8, 6), round(g["v"] / 8, 6)], "fieldUVUnreal": [round(g["u"] / 8, 6), round(-g["v"] / 8, 6)]})
    fd = {str(dd): [round(float(v), 6) for v in R.fade(np.array([dd]))] for dd in (30, 60, 100, 150, 200, 300, 600, 2000)}
    json.dump({"note": "candidate B values from field_r5_reference.py (float64); Unreal float32 should agree to ~1e-4 except within ~1 mm of a parcel edge", "params": R.P5, "fadeAtDistance [fade, kE, edgeStrength]": fd,
               "fieldMeanLinear": [round(float(v), 6) for v in FMEAN], "points": rows}, open(os.path.join(A.out, "field-r5-test-vectors.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    OUTF.append("field-r5-test-vectors.json"); NOTE["points"] = len(rows)
else: sys.exit("unknown sheet " + A.sheet)
json.dump({"sheet": A.sheet, "outputs": OUTF, "note": NOTE, "seconds": round(time.time() - t0, 1), "memory": {"capGB": A.cap_gb, "capApplied": CAPPED, "processPeak": capjob.mem()}},
          open(A.stats, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHEET_OK", A.sheet, OUTF, json.dumps(capjob.mem()), flush=True)
