# ART-GP-006D r5 (Claude, MAIN-181): the REFERENCE implementation (numpy, float64) of the r5 field variant - the same formulas as the
# Blender sample material, the UE recipe and its HLSL snippet (data/material-recipe-r5.json). Codex can compare an Unreal debug output at the
# site points of data/field-r5-test-vectors.json with the values computed here.
# All lengths in SITE METRES (x, y of the ART-GP-006C site frame; terrace centre = origin). UE local cm: x_site = Local.y / 100,
# y_site = Local.x / 100 (fbxConvention, r3 recipe).
#   Candidate A ("fade only"): r1 parcels / rows unchanged; crop-row detail fades to the layer mean between 60 and 200 m camera distance;
#                              the parcel edge band widens and weakens beyond 150 m.
#   Candidate B ("contour parcels", recommended): A + parcels laid out along the terrace contours (rings from T_QH_ParcelBands_LUT, cut
#                              along the arc into 46-120 m lengths with a per-band warp), crop rows following the contour in ~72 % of the
#                              parcels and radial in ~28 %, +-4 deg per-parcel row jitter and a per-parcel row phase.
import numpy as np
P5 = {"riseAzimuthDeg": 150.0, "lutTexels": 2048, "randomSize": 256, "bandColumn": 255, "radialIfOrientAbove": .72, "rowJitterDeg": 4.0, "fieldTileM": 8.0,
      "warpPeriodFactor": 3.1, "warpAmpFactor": .06, "fadeStartEndM": [60.0, 200.0], "edgeBandM": [.24, .56], "edgeRefDistanceM": 150.0, "edgeStrength": .85,
      "edgeSoilLinear": [.165, .108, .062], "edgeRoughness": .92, "rowPhaseMult": 7.31,
      "cropRamp": [[0.0, [1.0, 1.0, 1.0]], [.35, [1.10, 1.06, .80]], [.62, [1.32, 1.12, .78]], [.85, [.80, .70, .60]]], "oldParcelTileM": 240.0, "oldEdgeG": [.06, .14],
      "rowSpacingM": 8.0 / 11, "footprintRowPx": [2.0, 4.0]}
# Footprint term (Unreal only - Cycles has no screen derivatives): fp = metres per pixel along the worst screen axis
# = max(|ddx(P_site.xy)|, |ddy(P_site.xy)|); rowPx = rowSpacingM / fp; fadeFoot = 1 - smoothstep(2, 4, rowPx) (rows fully gone when one
# row spans 2 px or less); the row fade used is max(distance fade, fadeFoot). At eye height the rows alias from ~15 m on, which no
# distance curve alone can catch.
def sstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def crop_tint(c):
    out = np.ones(np.shape(c) + (3,))
    for pos, col in P5["cropRamp"]: out = np.where((np.asarray(c) >= pos)[..., None], np.array(col), out)   # constant ramp (r1)
    return out
def load_luts(bands_png, random_png):
    from PIL import Image
    return np.asarray(Image.open(bands_png).convert("RGBA"), np.float64), np.asarray(Image.open(random_png).convert("RGBA"), np.float64)
def contour(x, y, luts):
    """Candidate B parcel and row frame at site points (x, y). Returns a dict of arrays."""
    bands, rnd = luts; x, y = np.asarray(x, np.float64), np.asarray(y, np.float64); P = P5
    ra = np.radians(P["riseAzimuthDeg"]); xr, yr = x * np.cos(ra) + y * np.sin(ra), -x * np.sin(ra) + y * np.cos(ra)
    psi = np.arctan2(yr, xr)                                    # 0 on the rise azimuth; its jump (az 330 deg) lies outside the field sector
    theta = np.arctan2(y, x); r = np.hypot(x, y); rc = np.clip(r, 0, P["lutTexels"] - 1e-3); k = np.floor(rc).astype(int)
    T = bands[0, k]; s0, w, band, L = T[..., 0], T[..., 1], T[..., 2].astype(int), 2 * T[..., 3]   # NEAREST texel k (u = (k + .5) / 2048)
    s = (s0 + rc - k) / w; rho = k - s0 + w / 2                 # across the band 0..1 (inner -> outer); band mid radius
    q = rnd[band, P["bandColumn"]] / 255.0; o, ph, am = q[..., 0], q[..., 1], q[..., 2]   # band randoms: offset, warp phase, warp amount
    a = psi * rho; Pw = P["warpPeriodFactor"] * L; Aw = P["warpAmpFactor"] * Pw * am
    t = (a + Aw * np.sin(2 * np.pi * (a / Pw + ph))) / L + o; seg = np.floor(t); f = t - seg
    dtda = (1 + Aw * 2 * np.pi / Pw * np.cos(2 * np.pi * (a / Pw + ph))) / L
    edge = np.minimum(np.minimum(s, 1 - s) * w, np.minimum(f, 1 - f) / dtda * r / np.maximum(rho, 1e-6))   # metres to the nearest parcel edge
    col = (seg - 255 * np.floor(seg / 255)).astype(int); pr = rnd[band, col] / 255.0
    crop, orient, jit, phs = pr[..., 0], pr[..., 1], pr[..., 2], pr[..., 3]; radial = orient > P["radialIfOrientAbove"]
    alpha = (jit - .5) * 2 * np.radians(P["rowJitterDeg"]) + radial * (np.pi / 2)
    u0 = a + P["fieldTileM"] * ((phs * P["rowPhaseMult"]) % 1); v0 = -r + P["fieldTileM"] * phs
    u = np.cos(alpha) * u0 + np.sin(alpha) * v0; v = -np.sin(alpha) * u0 + np.cos(alpha) * v0
    return {"r": r, "psi": psi, "band": band, "s": s, "rho": rho, "L": L, "t": t, "seg": seg, "f": f, "edgeM": edge, "crop": crop, "radial": radial, "alphaRad": alpha,
            "PhiRad": theta + np.pi / 2 + alpha, "u": u, "v": v}
def fade(dcam):
    """distance fade of the crop-row detail (0 = full detail, 1 = layer mean) and the edge band scale / strength"""
    d = np.asarray(dcam, np.float64); kE = np.maximum(1.0, d / P5["edgeRefDistanceM"]); return sstep(*P5["fadeStartEndM"], d), kE, P5["edgeStrength"] / kE
def fade_footprint(fp_m):
    return 1 - sstep(*P5["footprintRowPx"], P5["rowSpacingM"] / np.maximum(np.asarray(fp_m, np.float64), 1e-9))
def edge_mask(edge_m, kE):
    e0, e1 = P5["edgeBandM"]; return 1 - sstep(e0 * kE, e1 * kE, edge_m)
def old_parcels(x, y, parcel_img):
    """r1 parcels: T_QH_FieldParcel_2k at site (x, y) / 240 m, image up = site +y (bilinear, wrap); edge metres = G * 4"""
    p = bilinear(parcel_img, np.asarray(x) / P5["oldParcelTileM"], np.asarray(y) / P5["oldParcelTileM"]) / 255.0
    return {"crop": p[..., 0], "edgeM": p[..., 1] * 4.0, "u": np.asarray(x, np.float64), "v": np.asarray(y, np.float64), "PhiRad": np.zeros(np.shape(x))}
def bilinear(img, u, v):
    """sample an (H, W, C) image like Blender / UE linear filtering with wrap: u to the right, v UP (Blender) - image row from the top = (1 - v) * H"""
    Hh, Ww = img.shape[:2]; px = (np.asarray(u) % 1) * Ww - .5; py = (1 - np.asarray(v) % 1) * Hh - .5
    x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int); fx, fy = (px - x0)[..., None], (py - y0)[..., None]
    x0 %= Ww; y0 %= Hh; x1, y1 = (x0 + 1) % Ww, (y0 + 1) % Hh
    return (img[y0, x0] * (1 - fx) + img[y0, x1] * fx) * (1 - fy) + (img[y1, x0] * (1 - fx) + img[y1, x1] * fx) * fy
def to_lin(c): c = np.asarray(c, np.float64); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def field_albedo(x, y, dcam, variant, field_bc_lin, field_mean_lin, luts=None, parcel_img=None, footprint_m=None):
    """linear field albedo (before macro variation) at site points: variant 'old' (r1), 'A' or 'B'; footprint_m adds the Unreal-only term"""
    par = contour(x, y, luts) if variant == "B" else old_parcels(x, y, parcel_img)
    det = bilinear(field_bc_lin, par["u"] / P5["fieldTileM"], par["v"] / P5["fieldTileM"])
    if variant == "old": fd, kE, st = np.zeros(np.shape(x)), np.ones(np.shape(x)), np.full(np.shape(x), P5["edgeStrength"]); em = 1 - sstep(*P5["oldEdgeG"], par["edgeM"] / 4.0)
    else:
        fd, kE, st = fade(dcam); em = edge_mask(par["edgeM"], kE)
        if footprint_m is not None: fd = np.maximum(fd, fade_footprint(footprint_m))
    bc = det + (np.asarray(field_mean_lin) - det) * fd[..., None]; bc = bc * crop_tint(par["crop"])
    return bc + (np.asarray(P5["edgeSoilLinear"]) - bc) * (em * st)[..., None], par
