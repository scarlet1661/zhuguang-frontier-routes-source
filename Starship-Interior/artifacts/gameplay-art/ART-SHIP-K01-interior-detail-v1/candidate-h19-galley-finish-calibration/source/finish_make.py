"""Builds the replacement maps of the three H19 finishes from the shipped maps, the UV geometry and finish_params.json.

python finish_make.py <package dir> <folder with the shipped T_*.png> [coat] [basin] [glaze]      (numpy + Pillow)

Nothing is drawn by hand. Each family reads the shipped maps of its own finish (read only), keeps what they carry of
colour, pattern and wear, and replaces the micro-relief and its roughness. Image row 0 is V = 1, as in the shipped
maps; ORM is R = 1 (no AO), G = roughness, B = metallic, all linear; Normal is tangent space, +Y up (OpenGL), as
finishes1038.py writes them. Writes <package>/coat|basin|glaze/T_<finish>_<channel>.png and measures.json.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image


def load(folder, key, chan):
    return np.asarray(Image.open(folder / f"T_{key}_{chan}.png").convert("RGB")).astype("f4")


def save(path, pix):
    Image.fromarray(np.clip(np.rint(pix), 0, 255).astype("u1"), "RGB").save(path, optimize=True)


def blur(a, sx, sy=None):
    """Periodic Gaussian blur, sigma in pixels along x and y."""
    sy = sx if sy is None else sy
    h, w = a.shape[:2]
    fx, fy = np.fft.fftfreq(w)[None, :], np.fft.fftfreq(h)[:, None]
    k = np.exp(-2 * np.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2))
    if a.ndim == 3:
        return np.stack([np.fft.ifft2(np.fft.fft2(a[..., i]) * k).real for i in range(a.shape[2])], -1).astype("f4")
    return np.fft.ifft2(np.fft.fft2(a) * k).real.astype("f4")


def band(rng, h, w, cm_x, cm_y, lo_cm, hi_cm, stretch_y=1.0):
    """Periodic noise holding only wavelengths lo..hi (cm on the surface), unit variance. stretch_y > 1 lengthens it along V."""
    fx = np.fft.fftfreq(w, d=cm_x)[None, :]
    fy = np.fft.fftfreq(h, d=cm_y)[:, None] * stretch_y
    f = np.hypot(fx, fy)
    k = ((f >= 1 / hi_cm) & (f <= 1 / lo_cm)).astype("f4")
    k = blur(k, 1.0)                                               # soft band edges, no ringing
    n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) * k).real
    return (n / n.std()).astype("f4")


def slopes(height, cm_x, cm_y):
    """Height in cm -> slopes (dz/dx, dz/dy with y up the image = +V)."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * cm_x)
    dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / (2 * cm_y)
    return dx, dy


def to_normal(sx, sy):
    n = np.stack([-sx, -sy, np.ones_like(sx)], -1)
    return 127.5 + 127.5 * n / np.linalg.norm(n, axis=-1, keepdims=True)


def from_normal(pix):
    n = pix / 127.5 - 1
    z = np.maximum(n[..., 2], 1e-3)
    return -n[..., 0] / z, -n[..., 1] / z


def mips(sx, sy, rough, levels=5):
    """Slope and roughness statistics down the mip chain (box filter), to see what a far view keeps."""
    rows = []
    for level in range(levels):
        s = float(np.sqrt((sx ** 2 + sy ** 2).mean()))
        rows.append(dict(mip=level, size=[sx.shape[1], sx.shape[0]], slopeRms=round(s, 5), slopeRmsDeg=round(float(np.degrees(np.arctan(s))), 3),
                         slopeRmsU=round(float(np.sqrt((sx ** 2).mean())), 5), slopeRmsV=round(float(np.sqrt((sy ** 2).mean())), 5),
                         roughMean=round(float(rough.mean() / 255), 4), roughStd=round(float(rough.std() / 255), 4)))
        if min(sx.shape) < 4:
            break
        half = lambda a: a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2].reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3))
        sx, sy, rough = half(sx), half(sy), half(rough)
    return rows


def period(a):
    """Strongest repeat inside the map (autocorrelation peak away from zero lag), as a share of the map and its strength 0..1."""
    a = a - a.mean()
    f = np.fft.fft2(a)
    ac = np.fft.ifft2(f * np.conj(f)).real
    ac /= ac[0, 0]
    h, w = a.shape
    ac[:h // 8, :w // 8] = 0; ac[:h // 8, -w // 8:] = 0; ac[-h // 8:, :w // 8] = 0; ac[-h // 8:, -w // 8:] = 0      # lags under an eighth of the map are the texture itself, not a repeat
    j, i = np.unravel_index(np.argmax(ac), ac.shape)
    return dict(lagU=round(min(i, w - i) / w, 4), lagV=round(min(j, h - j) / h, 4), strength=round(float(ac[j, i]), 4))


def wrap_step(a):
    """Largest jump across the map's own wrap edges against the typical neighbour step (1 = no worse than inside)."""
    inner = float(np.abs(np.diff(a, axis=1)).mean()) + 1e-9
    return dict(uEdge=round(float(np.abs(a[:, 0] - a[:, -1]).mean()) / inner, 3), vEdge=round(float(np.abs(a[0] - a[-1]).mean()) / (float(np.abs(np.diff(a, axis=0)).mean()) + 1e-9), 3))


# ------------------------------------------------------------------------------------------------ powder coat
def coat(package, shipped, P):
    key, p = "Coat1035", P["coat"]
    cm_x, cm_y = p["cmPerU"] / 2048, p["cmPerV"] / 2048
    rng = np.random.default_rng(p["seed"])
    orm, nor = load(shipped, key, "ORM"), load(shipped, key, "Normal")
    # what the shipped maps hold that is not coating texture: rolled door edges, palm polish, scuffs. Their per-texel
    # white noise (which a mip removes) is filtered away, the wear stays.
    sx0, sy0 = from_normal(nor)
    keep_x, keep_y = blur(sx0, p["keepSigmaPx"]), blur(sy0, p["keepSigmaPx"])
    rough0 = orm[..., 1]
    wear = blur(rough0, 3.0) - rough0.mean()                             # departures from the mean: palm polish, rolled edge, scuff
   # orange peel: the waviness bands a wave-scan separates (Wc 1-3 mm, Wd 3-10 mm, We 10-30 mm). Shorter ones (Wa, Wb,
    # under 1 mm) are below this map's texel (about 0.9 mm) and stay in roughness.
    height = sum(a * band(rng, 2048, 2048, cm_x, cm_y, lo, hi, p["sagStretch"]) for a, lo, hi in p["peelBandsCm"])
    px, py = slopes(height, cm_x, cm_y)
    gain = p["peelSlopeRms"] / float(np.sqrt((px ** 2 + py ** 2).mean()))
    px, py, height = px * gain, py * gain, height * gain
    polished = np.clip(-wear / p["polishFull"], 0, 1)                     # where hands have polished it the peel is worn flatter
    px, py = px * (1 - p["polishFlattens"] * polished), py * (1 - p["polishFlattens"] * polished)
    rough = p["roughMean"] * 255 + blur(rough0, 1.0) - rough0.mean() + p["peelRoughCoupling"] * 255 * (height / height.std())      # every shipped departure is kept, only its per-texel noise is filtered
    out = package / "coat"
    out.mkdir(exist_ok=True)
    save(out / f"T_{key}_ORM.png", np.stack([np.full_like(rough, 255), rough, orm[..., 2]], -1))
    save(out / f"T_{key}_Normal.png", to_normal(keep_x + px, keep_y + py))
    sx1, sy1 = from_normal(load(out, key, "Normal"))
    r1 = load(out, key, "ORM")[..., 1]
    return dict(finish=key, exported=["ORM", "Normal"], baseColor="shipped map is used unchanged", size=[2048, 2048], cmPerTexel=[round(cm_x, 4), round(cm_y, 4)],
                peelHeightRmsMicrometre=round(float(height.std() * 1e4), 2), peelHeightPeakToValleyMicrometre=round(float(np.ptp(height) * 1e4), 1),
                before=mips(sx0, sy0, rough0), after=mips(sx1, sy1, r1), repeat=dict(normalU=period(sx1), rough=period(r1)), wrap=dict(normal=wrap_step(sx1), rough=wrap_step(r1)),
                wearKept=dict(roughMinBefore=float(rough0.min()), roughMinAfter=float(r1.min()), palmPolishTexelsBefore=int((rough0 < rough0.mean() - 25).sum()), palmPolishTexelsAfter=int((r1 < r1.mean() - 25).sum())))


# ------------------------------------------------------------------------------------------------ basin
def lic(noise, dx, dy, length):
    """Line integral convolution: smears noise along the unit direction field (pixels), both ways, periodic."""
    h, w = noise.shape
    yy, xx = np.mgrid[0:h, 0:w].astype("f4")
    acc = noise.copy()
    for sign in (1, -1):
        x, y = xx.copy(), yy.copy()
        for _ in range(length):
            i, j = np.rint(x).astype("i4") % w, np.rint(y).astype("i4") % h
            x += sign * dx[j, i]; y += sign * dy[j, i]
            acc += noise[np.rint(y).astype("i4") % h, np.rint(x).astype("i4") % w]
    return acc / (2 * length + 1)


def basin(package, shipped, P):
    key, p = "Basin1032", P["basin"]
    n = 2048
    cm_x, cm_y = p["cmPerU"] / n, p["cmPerV"] / n
    rng = np.random.default_rng(p["seed"])
    geo = np.load(package / "context/uv-geometry.npz")
    up = lambda a: np.asarray(Image.fromarray(a[::-1].astype("f4")).resize((n, n), Image.BILINEAR))
    z, nz = up(geo["basin_pos"][..., 2]), up(geo["basin_nor"][..., 2])
    cover = up(geo["basin_cover"].astype("f4")) > .5
    deck_z, floor_z = float(np.quantile(z[cover], .9)), float(np.quantile(z[cover & (nz > .9)], .002))
    zs = blur(np.where(cover, z, deck_z), 3)
    gx, gy = slopes(zs, cm_x, cm_y)                                     # ship slope of the pressed sheet, seen from above
    steep = np.hypot(gx, gy)
    wall = np.clip((steep - p["wallFromSlope"]) / p["wallFromSlope"], 0, 1)          # 0 flat, 1 wall
    bowl = blur((zs < deck_z - 0.4).astype("f4"), 6)
    floor = np.clip(bowl * (1 - wall) * (zs < floor_z + 2.0), 0, 1)
    # bend lines: where the sheet turns (deck into wall, wall into floor) - curvature of the height seen from above
    cxx, _ = slopes(gx, cm_x, cm_y); _, cyy = slopes(gy, cm_x, cm_y)
    bend = np.clip(blur(np.abs(cxx + cyy), 2) / p["bendFromCurvature"], 0, 1) * (bowl > .05)
    # direction of the finish in texture space (unit, pixels): the deck keeps the sheet's rolling/belt direction along U
    # (as shipped); on the drawn walls the belt runs round the bowl, i.e. along the height contours.
    tx, ty = -gy, gx                                                     # contour direction (perpendicular to the slope), in cm
    tpx, tpy = tx / cm_x, -ty / cm_y                                     # to pixel steps (image y runs down)
    norm = np.maximum(np.hypot(tpx, tpy), 1e-6)
    tpx, tpy = tpx / norm, tpy / norm
    flip = tpx < 0
    tpx, tpy = np.where(flip, -tpx, tpx), np.where(flip, -tpy, tpy)
    dxp, dyp = (1 - wall) + wall * tpx, wall * tpy
    norm = np.maximum(np.hypot(dxp, dyp), 1e-6)
    dxp, dyp = (dxp / norm).astype("f4"), (dyp / norm).astype("f4")
    # the top-down unwrap squeezes the walls: one texel across a wall is several texels of sheet, so the lay drawn
    # there is made coarser across by that factor to keep the same pitch on the metal.
    squeeze = np.sqrt(1 + np.minimum(steep, 6.0) ** 2)
    white = rng.standard_normal((n, n)).astype("f4")
    coarse = blur(white, 1.6); coarse /= coarse.std()
    src = np.where(squeeze > 1.6, coarse, white)
    fine = lic(src, dxp, dyp, p["layLengthPx"]); fine /= fine.std()
    broad = lic(blur(white, 3.0) / blur(white, 3.0).std(), dxp, dyp, p["layLengthPx"] * 2); broad /= broad.std()
    lay = (p["layFine"] * blur(fine, p["grooveSigmaPx"]) / blur(fine, p["grooveSigmaPx"]).std() + p["layBroad"] * broad)
    lay /= lay.std()
    lay = np.where(wall > .3, blur(lay, p["wallSmoothPx"]), lay) * (1 - p["wallLayDrop"] * wall)      # the squeezed walls would otherwise read harsher than the deck
    lay = lay * np.clip((p["squeezeGone"] - squeeze) / (p["squeezeGone"] - p["squeezeFull"]), p["steepKeeps"], 1)      # where one texel spans millimetres of wall no lay can be drawn: it fades to a plain satin
    orm, nor = load(shipped, key, "ORM"), load(shipped, key, "Normal")
    rough0, metal0 = orm[..., 1], orm[..., 2]
    sx0, sy0 = from_normal(nor)
    # the shipped lay runs along U everywhere: a long box along U finds it, what is left is wear (scuff arcs, tap ring, drain).
    box = lambda a: blur(a, p["shippedLayBoxPx"], 0.01)
    wear_r = (rough0 - box(rough0))
    wear_r = np.where(np.abs(wear_r) > p["wearFloor"], wear_r, 0)
    wear_r = blur(wear_r, 0.7)
    wear_x, wear_y = sx0 - box(sx0), sy0 - box(sy0)
    big = np.hypot(wear_x, wear_y) > p["wearSlopeFloor"]
    wear_x, wear_y = np.where(big, wear_x, 0), np.where(big, wear_y, 0)
    # grooves: height varies across the lay only
    height = lay * 1e-4                                                  # provisional, rescaled to the slope target below
    hx, hy = slopes(height, cm_x, cm_y)
    gain = p["laySlopeRms"] / float(np.sqrt((hx ** 2 + hy ** 2)[cover].mean()))
    hx, hy = hx * gain, hy * gain
    soften = 1 - p["bendPolish"] * bend                                  # the die radius burnishes the lay on the bends
    hx, hy = hx * soften, hy * soften
    rough = (blur(rough0, p["baseSigmaPx"]) + p["layRough"] * 255 * lay * soften - p["bendRoughDrop"] * 255 * bend
             - p["floorRoughDrop"] * 255 * floor * (0.5 + 0.5 * broad.clip(-1, 1)) + wear_r)
    rough += p["roughMean"] * 255 - rough[cover].mean()
    out = package / "basin"
    out.mkdir(exist_ok=True)
    save(out / f"T_{key}_ORM.png", np.stack([np.full_like(rough, 255), rough, metal0], -1))
    save(out / f"T_{key}_Normal.png", to_normal(hx + wear_x, hy + wear_y))
    Image.fromarray(np.stack([127.5 + 127.5 * dxp, 127.5 - 127.5 * dyp, 255 * wall], -1).clip(0, 255).astype("u1")).resize((512, 512), Image.BILINEAR).save(out / "direction-field.png")
    sx1, sy1 = from_normal(load(out, key, "Normal"))
    r1 = load(out, key, "ORM")[..., 1]
    # is the lay really along the field? slope along the direction against slope across it, by zone
    lwx, lwy = dxp * cm_x, -dyp * cm_y                                   # the lay as a ship direction (image y runs down, V up)
    ln = np.maximum(np.hypot(lwx, lwy), 1e-9)
    lwx, lwy = lwx / ln, lwy / ln
    along = lambda sx, sy: sx * lwx + sy * lwy
    across = lambda sx, sy: sy * lwx - sx * lwy
    zones = {}
    for name, m in (("deck", cover & (bowl < .02)), ("walls", cover & (wall > .8) & (bowl > .5)), ("floor", cover & (floor > .8))):
        a0, c0 = float(np.sqrt((along(sx0, sy0)[m] ** 2).mean())), float(np.sqrt((across(sx0, sy0)[m] ** 2).mean()))
        a1, c1 = float(np.sqrt((along(sx1, sy1)[m] ** 2).mean())), float(np.sqrt((across(sx1, sy1)[m] ** 2).mean()))
        zones[name] = dict(texels=int(m.sum()), before=dict(alongLay=round(a0, 5), acrossLay=round(c0, 5), ratio=round(c0 / max(a0, 1e-9), 2)),
                           after=dict(alongLay=round(a1, 5), acrossLay=round(c1, 5), ratio=round(c1 / max(a1, 1e-9), 2)),
                           roughBefore=round(float(rough0[m].mean() / 255), 4), roughAfter=round(float(r1[m].mean() / 255), 4))
    return dict(finish=key, exported=["ORM", "Normal"], baseColor="shipped map is used unchanged", metallic="shipped channel is carried over unchanged", size=[n, n], cmPerTexel=[round(cm_x, 4), round(cm_y, 4)],
                zonesTexels=dict(deckZ=round(deck_z, 2), floorZ=round(floor_z, 2), wallShare=round(float((wall > .5)[cover].mean()), 4), bendShare=round(float((bend > .5)[cover].mean()), 4)),
                layDirection=zones, before=mips(sx0, sy0, rough0), after=mips(sx1, sy1, r1), repeat=dict(rough=period(r1)),
                wearKept=dict(tapRingTexelsBefore=int((rough0 > rough0.mean() + 40).sum()), tapRingTexelsAfter=int((r1 > r1.mean() + 40).sum()), scuffTexelsBefore=int((rough0 < rough0.mean() - 25).sum()), scuffTexelsAfter=int((r1 < r1.mean() - 25).sum()),
                              roughMaxBefore=float(rough0.max()), roughMaxAfter=float(r1.max())))


# ------------------------------------------------------------------------------------------------ glaze
def glaze(package, shipped, P):
    key, p = "Glaze1035", P["glaze"]
    w, h = 2048, 768
    rng = np.random.default_rng(p["seed"])
    col, orm, nor = load(shipped, key, "BaseColor"), load(shipped, key, "ORM"), load(shipped, key, "Normal")
    v = (1 - (np.arange(h) + .5) / h)[:, None] * np.ones((1, w), "f4")
    u = ((np.arange(w) + .5) / w)[None, :] * np.ones((h, 1), "f4")
    cm_v = p["cmPerV"] / h
    rough0 = orm[..., 1]
    sx0, sy0 = from_normal(nor)
    # shipped: a regular sine of 45.7 rings per V in normal and roughness, and iron flecks. The flecks are kept.
    fleck_r = rough0 - blur(rough0, 6); fleck_r = np.where(fleck_r > p["fleckFloor"], fleck_r, 0)
    fleck_m = np.clip(fleck_r / 20, 0, 1)
    fx, fy = sx0 * fleck_m, sy0 * fleck_m
    tint = np.stack([np.median(col[:, i * 512:(i + 1) * 512].reshape(-1, 3), 0) for i in range(4)])          # the four glaze colours, as shipped
    column = np.minimum((u * 4).astype("i4"), 3)
    # throwing rings: functions of V only, so they close round every piece whatever its island width
    line = lambda lo, hi: band(rng, h, 8, 1.0, cm_v, lo, hi)[:, :1] * np.ones((1, w), "f4")
    rings = p["ringMix"][0] * line(*p["ringCm"][0]) + p["ringMix"][1] * line(*p["ringCm"][1])
    rings /= rings.std()
    # glaze thickness in mm: nominal, thicker in the ring valleys and where it ran down and gathered above the foot,
    # thinner on the lip and on ring crests; zero on the wiped foot.
    foot_edge = p["footEdgeV"]
    foot = np.clip((foot_edge - v) / p["footEdgeSoftV"] + .5, 0, 1)                    # 1 = bare body
    pool = np.exp(-np.clip(v - foot_edge, 0, 1) / p["poolLengthV"])                     # run-down gathers just above the glaze line
    lips = np.zeros_like(v)
    for u0, u1, v_lip in p["lips"]:
        lips = np.maximum(lips, ((u >= u0) & (u <= u1)) * np.exp(-((v - v_lip) / p["lipHalfWidthV"]) ** 2))
    thick = p["thicknessMm"] * (1 - p["ringThickness"] * rings.clip(-2.5, 2.5) / 2.5 + p["poolGain"] * pool - p["lipThin"] * lips) * (1 - foot)
    rel = thick / p["thicknessMm"] - 1                                                 # -1 bare ... 0 nominal ... + pooled
    body = np.array(p["bodyColour"], "f4")
    grit = band(rng, h, w, p["cmPerU"] / w, cm_v, 0.05, 0.25)
    # colour: a tinted glaze deepens where it lies thick and goes pale toward the body where it is thin (breaking)
    deep = np.clip(rel, -1, 1.5)[..., None]
    lum = col.mean(-1, keepdims=True)
    glazed = (lum + (col - lum) * (1 + p["satGain"] * deep)) * (1 - p["thickDarkens"] * deep)
    thin = np.clip(-rel / p["breakAt"], 0, 1)[..., None] * (1 - foot)[..., None]
    glazed = glazed * (1 - p["breakShows"] * thin) + (body + 14) * p["breakShows"] * thin
    bare = body + (p["bodyGrit"] * grit + 2.0 * rings)[..., None] - (fleck_m * 30)[..., None]
    out_col = glazed * (1 - foot[..., None]) + bare * foot[..., None]
    # relief: the glaze surface follows the rings softened; a rounded bead where the glaze stops; grit on the bare body
    height = (1 - foot) * (p["ringHeightMm"] * rings + thick - p["thicknessMm"]) * 0.1 + foot * p["bodyGritHeightMm"] * grit * 0.1     # cm
    hx, hy = slopes(height, p["cmPerU"] / w, cm_v)
    cap = p["slopeCap"]
    hx, hy = np.clip(hx, -cap, cap), np.clip(hy, -cap, cap)
    rough = (p["roughGlaze"] * 255 + p["roughByThickness"] * 255 * (-np.clip(rel, -1, 1.2))) * (1 - foot) + (p["roughBody"] * 255 + 10 * grit) * foot + fleck_r * (1 - foot)
    out = package / "glaze"
    out.mkdir(exist_ok=True)
    save(out / f"T_{key}_BaseColor.png", out_col)
    save(out / f"T_{key}_ORM.png", np.stack([np.full_like(rough, 255), rough, orm[..., 2]], -1))
    save(out / f"T_{key}_Normal.png", to_normal(hx + fx, hy + fy))
    sx1, sy1 = from_normal(load(out, key, "Normal"))
    r1, c1 = load(out, key, "ORM")[..., 1], load(out, key, "BaseColor")
    glazed_rows = (v[:, 0] > foot_edge + 0.02)
    spectrum = lambda s: np.abs(np.fft.rfft(s[:, 100] - s[:, 100].mean()))
    k0, k1 = spectrum(sy0), spectrum(sy1)
    return dict(finish=key, exported=["BaseColor", "ORM", "Normal"], size=[w, h], cmPerTexelV=round(cm_v, 4),
                tintsShipped=np.round(tint, 1).tolist(),
                tintAfterOnGlazedRows=[np.round(np.median(c1[glazed_rows][:, i * 512:(i + 1) * 512].reshape(-1, 3), 0), 1).tolist() for i in range(4)],
                footBand=dict(vBelow=foot_edge, texelRows=int((v[:, 0] < foot_edge).sum()), bodyColour=p["bodyColour"], roughBody=p["roughBody"]),
                thicknessMm=dict(nominal=p["thicknessMm"], min=round(float(thick[glazed_rows].min()), 3), max=round(float(thick.max()), 3)),
                regularRing=dict(shippedStrongestRingsPerV=int(np.argmax(k0[3:]) + 3), shippedPeakShare=round(float(k0[3:].max() / k0[3:].sum()), 3),
                                 afterStrongestRingsPerV=int(np.argmax(k1[3:]) + 3), afterPeakShare=round(float(k1[3:].max() / k1[3:].sum()), 3)),
                before=mips(sx0, sy0, rough0), after=mips(sx1, sy1, r1),
                uSeam="rings, thickness, foot and lip are functions of V only; only the shipped flecks and the body grit vary along U",
                lips=p["lips"], fleckTexelsBefore=int((rough0 - blur(rough0, 6) > p["fleckFloor"]).sum()), fleckTexelsAfter=int(((r1 - blur(r1, 6)) * (v > foot_edge + .01) > p["fleckFloor"]).sum()))


def main():
    package, shipped = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    which = sys.argv[3:] or ["coat", "basin", "glaze"]
    P = json.loads((package / "source/finish_params.json").read_text(encoding="utf8"))
    path = package / "measures.json"
    report = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    for name in which:
        key = dict(coat="Coat1035", basin="Basin1032", glaze="Glaze1035")[name]
        before = {c: hashlib.sha256((shipped / f"T_{key}_{c}.png").read_bytes()).hexdigest() for c in ("BaseColor", "ORM", "Normal")}
        row = dict(coat=coat, basin=basin, glaze=glaze)[name](package, shipped, P)
        row["shippedSHA256"] = before
        row["exportedSHA256"] = {c: hashlib.sha256((package / name / f"T_{key}_{c}.png").read_bytes()).hexdigest() for c in row["exported"]}
        row["exportedBytes"] = {c: (package / name / f"T_{key}_{c}.png").stat().st_size for c in row["exported"]}
        row["shippedBytes"] = {c: (shipped / f"T_{key}_{c}.png").stat().st_size for c in ("BaseColor", "ORM", "Normal")}
        assert before == {c: hashlib.sha256((shipped / f"T_{key}_{c}.png").read_bytes()).hexdigest() for c in before}
        report[name] = row
        print("MADE", name, json.dumps({k: row[k] for k in row if k in ("after", "layDirection", "regularRing", "peelHeightRmsMicrometre", "thicknessMm", "wearKept", "repeat", "wrap")}, ensure_ascii=False)[:1800])
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
