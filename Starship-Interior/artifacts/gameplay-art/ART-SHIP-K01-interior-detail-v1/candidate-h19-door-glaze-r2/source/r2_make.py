"""Round 2 maps of Coat1035 (cabinet doors) and Glaze1035 (tableware).

python r2_make.py <package dir> <folder with the pre-63A shipped T_*.png> <folder with the 63A T_*.png> [coat] [glaze]

Round 1 (shipped as 63A) changed normal and roughness only on the doors; under the galley's soft light the client
capture moved by 0.54/255. Round 2 puts what tells a powder coat and a dipped glaze where diffuse light shows it:
the coat thin and pale on convex folds, gathered in the creases, shaded round what is screwed onto it, toned where
hands polish it; the glaze stopping in a wavy line above a bare foot with a gathered bead over it. Built from the
pre-63A shipped maps and the model's own geometry (context/coat-geometry.npz); helpers come from round 1's
finish_make.py, kept here unchanged. Same sizes and channels as shipped; ORM red now carries a local occlusion.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from finish_make import load, save, blur, band, slopes, to_normal, from_normal, mips, period, wrap_step

sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
lum = lambda rgb: rgb @ np.array([0.2126, 0.7152, 0.0722], "f4")


def up(a, size):
    """Bilinear upsample of a float map to (w, h)."""
    return np.asarray(Image.fromarray(a.astype("f4"), "F").resize(size, Image.BILINEAR))


def half(a):
    return a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2].reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, *a.shape[2:]).mean((1, 3))


def tone_mips(new, old, mask=None, levels=4):
    """How much of the BaseColor change a far view keeps: luminance difference new - old down the mip chain."""
    d = lum(new) - lum(old)
    rows = []
    for level in range(levels):
        rows.append(dict(mip=level, meanAbs=round(float(np.abs(d).mean()), 3), p99Abs=round(float(np.percentile(np.abs(d), 99)), 2), maxAbs=round(float(np.abs(d).max()), 2), mean=round(float(d.mean()), 3)))
        d = half(d)
    return rows


# ------------------------------------------------------------------------------------------------ powder coat
def coat(package, shipped, r1, P):
    key, p = "Coat1035", P["coat"]
    n = 2048
    cm_x, cm_y = p["cmPerU"] / n, p["cmPerV"] / n
    rng = np.random.default_rng(p["seed"])
    col0, orm0, nor0 = load(shipped, key, "BaseColor"), load(shipped, key, "ORM"), load(shipped, key, "Normal")
    geo = np.load(package / "context/coat-geometry.npz")
    gp, gn, gc = geo["coat_pos"][::-1], geo["coat_nor"][::-1], geo["coat_cover"][::-1]          # row 0 = V 1, like the images
    piece = geo["coat_piece"][::-1]
    # curvature of the real sheet from the rasterised normals: + on a convex fold (ridge), - in a crease
    def d(a, axis):
        return (np.roll(a, -1, axis) - np.roll(a, 1, axis)) / 2
    same = lambda axis: gc & np.roll(gc, 1, axis) & np.roll(gc, -1, axis) & (np.roll(piece, 1, axis) == piece) & (np.roll(piece, -1, axis) == piece)
    curv = np.zeros(gc.shape, "f4")
    for axis in (0, 1):
        dp, dn = d(gp, axis), d(gn, axis)
        k = (dn * dp).sum(-1) / np.maximum((dp * dp).sum(-1), 1e-6)
        curv += np.where(same(axis) & ((dp * dp).sum(-1) < 4.0), k, 0)
    ridge = np.clip(up(blur(np.clip(curv / p["curvatureFullPerCm"], 0, 1), p["foldWidthPx"] / 2), (n, n)) * 1.6, 0, 1)
    crease = np.clip(up(blur(np.clip(-curv / p["curvatureFullPerCm"], 0, 1), p["foldWidthPx"] / 2), (n, n)) * 1.6, 0, 1)
    cover = up(gc.astype("f4"), (n, n)) > 0.5
    # what is screwed onto the coat (grip feet, hinge flanges, pintle bosses): a shaded, dust-holding margin round each
    things = json.loads((package / "context/coat-objects.json").read_text(encoding="utf8"))["standingOnDoors"]
    things = [t for t in things if any(k in t["object"] for k in ("grip foot", "hinge bed", "pressed hinge flange", "pintle boss"))]
    contact = np.zeros(gc.shape, "f4")
    for t in things:
        lo, hi = np.array(t["min"], "f4"), np.array(t["max"], "f4")
        near_y = (gp[..., 1] > lo[1] - 1.0) & (gp[..., 1] < hi[1] + 1.0) & gc
        dx = np.maximum(np.maximum(lo[0] - gp[..., 0], gp[..., 0] - hi[0]), 0)
        dz = np.maximum(np.maximum(lo[2] - gp[..., 2], gp[..., 2] - hi[2]), 0)
        contact = np.maximum(contact, np.where(near_y, np.exp(-np.hypot(dx, dz) / p["contactReachCm"]), 0))
    contact = up(contact, (n, n))
    # the shipped maps already say where hands polish the doors (roughness only): keep it and give it its tone
    sx0, sy0 = from_normal(nor0)
    rough0 = orm0[..., 1]
    wear = blur(rough0, 3.0) - rough0.mean()
    polished = np.clip(-wear / p["polishFull"], 0, 1)
    # film build varies over a hand's width; thin sheet is never flat (oil canning): both live at wavelengths every mip keeps
    film = band(rng, n, n, cm_x, cm_y, *p["filmBandsCm"])
    can = band(rng, n, n, cm_x, cm_y, *p["canBandsCm"])
    cx, cy = slopes(can, cm_x, cm_y)
    g = p["canSlopeRms"] / float(np.sqrt((cx ** 2 + cy ** 2).mean()))
    cx, cy = cx * g, cy * g
    height = sum(a * band(rng, n, n, cm_x, cm_y, lo, hi, p["sagStretch"]) for a, lo, hi in p["peelBandsCm"])
    px, py = slopes(height, cm_x, cm_y)
    g = p["peelSlopeRms"] / float(np.sqrt((px ** 2 + py ** 2).mean()))
    flat = (1 - p["polishFlattens"] * polished) * (1 - p["ridgePeelFlattens"] * np.maximum(ridge, crease))      # the coat is drawn tight over a fold and levelled in a crease
    px, py = px * g * flat, py * g * flat
    rough = (p["roughMean"] * 255 + blur(rough0, 1.0) - rough0.mean() + 255 * (p["filmRough"] * film - p["ridgeRoughDrop"] * ridge + p["creaseRoughRise"] * crease + 0.03 * contact))
    occl = 255 * (1 - p["creaseOcclusion"] * crease) * (1 - p["contactOcclusion"] * contact)
    delta = p["ridgeLighter"] * ridge - p["creaseDarker"] * crease - p["contactDarker"] * contact - p["polishDarker"] * polished + p["filmTone"] * film
    delta -= delta[cover].mean()                                                     # the door keeps its shipped base tone
    delta = np.where(cover, delta, 0)
    warm = p["polishWarm"] * polished
    out_col = col0 + delta[..., None] + np.stack([warm, 0 * warm, -warm], -1)
    out = package / "coat"
    out.mkdir(exist_ok=True)
    save(out / f"T_{key}_BaseColor.png", out_col)
    save(out / f"T_{key}_ORM.png", np.stack([occl, rough, orm0[..., 2]], -1))
    save(out / f"T_{key}_Normal.png", to_normal(blur(sx0, p["keepSigmaPx"]) + px + cx, blur(sy0, p["keepSigmaPx"]) + py + cy))
    c1, o1 = load(out, key, "BaseColor"), load(out, key, "ORM")
    sx1, sy1 = from_normal(load(out, key, "Normal"))
    sxr, syr = from_normal(load(r1, key, "Normal"))
    rr = load(r1, key, "ORM")[..., 1]
    masks = dict(ridge=ridge > .5, crease=crease > .5, contact=contact > .5, polished=polished > .5, field=cover & (ridge < .05) & (crease < .05) & (contact < .05) & (polished < .05))
    return dict(finish=key, exported=["BaseColor", "ORM", "Normal"], size=[n, n], cmPerTexel=[round(cm_x, 4), round(cm_y, 4)],
                texels={k: int(m.sum()) for k, m in masks.items()}, coverShare=round(float(cover.mean()), 4),
                toneStepOnMask={k: round(float((lum(c1) - lum(col0))[m].mean()), 2) for k, m in masks.items() if m.any()},
                roughOnMask={k: round(float(o1[..., 1][m].mean() / 255), 3) for k, m in masks.items() if m.any()},
                occlusionOnMask={k: round(float(o1[..., 0][m].mean() / 255), 3) for k, m in masks.items() if m.any()},
                baseToneMean=dict(shipped=np.round(col0[cover].astype("f8").mean(0), 2).tolist(), after=np.round(c1[cover].astype("f8").mean(0), 2).tolist()),
                toneMipsAgainstShipped=tone_mips(c1, col0),
                shipped58A=mips(sx0, sy0, rough0), round1_63A=mips(sxr, syr, rr), round2=mips(sx1, sy1, o1[..., 1]),
                repeat=dict(normalU=period(sx1), rough=period(o1[..., 1]), tone=period(lum(c1) - lum(col0))), wrap=dict(normal=wrap_step(sx1), rough=wrap_step(o1[..., 1])),
                wearKept=dict(palmPolishTexelsShipped=int((rough0 < rough0.mean() - 25).sum()), palmPolishTexelsAfter=int(((o1[..., 1] < o1[..., 1][masks["field"]].mean() - 25) & (ridge < .05) & (contact < .05)).sum())))


# ------------------------------------------------------------------------------------------------ glaze
def glaze(package, shipped, r1, P):
    key, p = "Glaze1035", P["glaze"]
    w, h = 2048, 768
    rng = np.random.default_rng(p["seed"])
    col, orm, nor = load(shipped, key, "BaseColor"), load(shipped, key, "ORM"), load(shipped, key, "Normal")
    v = (1 - (np.arange(h) + .5) / h)[:, None] * np.ones((1, w), "f4")
    u = ((np.arange(w) + .5) / w)[None, :] * np.ones((h, 1), "f4")
    cm_v = p["cmPerV"] / h
    rough0 = orm[..., 1]
    sx0, sy0 = from_normal(nor)
    fleck_r = rough0 - blur(rough0, 6); fleck_r = np.where(fleck_r > p["fleckFloor"], fleck_r, 0)
    fleck_m = np.clip(fleck_r / 20, 0, 1)
    fx, fy = sx0 * fleck_m, sy0 * fleck_m
    line = lambda lo, hi: band(rng, h, 8, 1.0, cm_v, lo, hi)[:, :1] * np.ones((1, w), "f4")
    rings = p["ringMix"][0] * line(*p["ringCm"][0]) + p["ringMix"][1] * line(*p["ringCm"][1])
    rings /= rings.std()
    # the glaze line: the piece was held by its foot and dipped, so the glaze stops a few millimetres up in a line that
    # wanders; it closes round each piece because the wander is periodic over that piece's own island width.
    stop = np.full((1, w), p["footZeroV"] + p["stopHeightCm"] / p["cmPerVOnTableware"], "f4")
    uu = u[:1]
    for u0, u1, _ in reversed(p["pieces"]):                        # the pieces listed first (mug, dining bowl) win where islands overlap
        t = (uu - u0) / (u1 - u0)
        wave = sum(a * np.sin(2 * np.pi * k * t + rng.uniform(0, 2 * np.pi)) for k, a in ((1, .55), (2, .5), (3, .35), (5, .25)))
        inside = (uu >= u0) & (uu <= u1)
        stop = np.where(inside, p["footZeroV"] + (p["stopHeightCm"] + p["stopWaveCm"] * wave / 0.85) / p["cmPerVOnTableware"], stop)
    foot = np.clip((stop - v) / p["stopSoftV"] + .5, 0, 1)                             # 1 = bare body
    above = np.clip(v - stop, 0, 1)
    bead = np.exp(-above / p["beadLengthV"])                                            # the roll of glaze that hung at the line when it was lifted out
    pool = np.exp(-above / p["poolLengthV"])
    lips = np.zeros_like(v)
    for u0, u1, v_lip in p["lips"]:
        lips = np.maximum(lips, ((u >= u0) & (u <= u1)) * np.exp(-((v - v_lip) / p["lipHalfWidthV"]) ** 2))
    thick = p["thicknessMm"] * (1 - p["ringThickness"] * rings.clip(-2.5, 2.5) / 2.5 + p["beadGain"] * bead + p["poolGain"] * pool - p["lipThin"] * lips) * (1 - foot)
    rel = thick / p["thicknessMm"] - 1
    body = np.array(p["bodyColour"], "f4")
    grit = band(rng, h, w, p["cmPerU"] / w, cm_v, 0.05, 0.25)
    deep = np.clip(rel, -1, 1.5)[..., None]
    grey = col.mean(-1, keepdims=True)
    glazed = (grey + (col - grey) * (1 + p["satGain"] * deep)) * (1 - p["thickDarkens"] * deep)
    thin = np.clip(-rel / p["breakAt"], 0, 1)[..., None] * (1 - foot)[..., None]
    glazed = glazed * (1 - p["breakShows"] * thin) + (body + 14) * p["breakShows"] * thin
    bare = body + (p["bodyGrit"] * grit + 2.0 * rings)[..., None] - (fleck_m * 30)[..., None]
    out_col = glazed * (1 - foot[..., None]) + bare * foot[..., None]
    height = (1 - foot) * (p["ringHeightMm"] * rings + thick - p["thicknessMm"]) * 0.1 + foot * p["bodyGritHeightMm"] * grit * 0.1
    hx, hy = slopes(height, p["cmPerU"] / w, cm_v)
    hx, hy = np.clip(hx, -p["slopeCap"], p["slopeCap"]), np.clip(hy, -p["slopeCap"], p["slopeCap"])
    rough = (p["roughGlaze"] * 255 + p["roughByThickness"] * 255 * (-np.clip(rel, -1, 1.2))) * (1 - foot) + (p["roughBody"] * 255 + 10 * grit) * foot + fleck_r * (1 - foot)
    out = package / "glaze"
    out.mkdir(exist_ok=True)
    save(out / f"T_{key}_BaseColor.png", out_col)
    save(out / f"T_{key}_ORM.png", np.stack([np.full_like(rough, 255), rough, orm[..., 2]], -1))
    save(out / f"T_{key}_Normal.png", to_normal(hx + fx, hy + fy))
    c1, r1map = load(out, key, "BaseColor"), load(out, key, "ORM")[..., 1]
    sx1, sy1 = from_normal(load(out, key, "Normal"))
    cr, rr = load(r1, key, "BaseColor"), load(r1, key, "ORM")[..., 1]
    sxr, syr = from_normal(load(r1, key, "Normal"))
    x0, x1 = int(p["pieces"][0][0] * w), int(p["pieces"][0][1] * w)                    # the mug's columns
    rows = lambda v0, v1: slice(int((1 - v1) * h), int((1 - v0) * h))
    wall = rows(0.07, 0.40)
    glazed_rows = v[:, 0] > float(stop.max()) + 0.03
    stop_cm = (stop[0] - p["footZeroV"]) * p["cmPerVOnTableware"]
    return dict(finish=key, exported=["BaseColor", "ORM", "Normal"], size=[w, h],
                glazeLine=dict(heightCmOnMug=[round(float(stop_cm[x0:x1].min()), 3), round(float(stop_cm[x0:x1].max()), 3)], heightCmElsewhere=round(float(p["stopHeightCm"]), 3),
                               closesRoundEachPiece=[dict(piece=name, stepAcrossSeamCm=round(float(abs(stop_cm[int(a * w) + 1] - stop_cm[int(b * w) - 1])), 4)) for a, b, name in p["pieces"]],
                               bareRowsOnMug=int(foot[:, (x0 + x1) // 2].sum()), round1BareRows=int((v[:, 0] < 0.040).sum())),
                thicknessMm=dict(nominal=p["thicknessMm"], min=round(float(thick[glazed_rows].min()), 3), max=round(float(thick.max()), 3)),
                mugWallToneStd=dict(shipped58A=round(float(lum(col)[wall, x0:x1].mean(1).std()), 2), round1_63A=round(float(lum(cr)[wall, x0:x1].mean(1).std()), 2), round2=round(float(lum(c1)[wall, x0:x1].mean(1).std()), 2)),
                tintsShipped=[np.round(np.median(col[:, i * 512:(i + 1) * 512].reshape(-1, 3), 0), 1).tolist() for i in range(4)],
                tintAfterOnGlazedRows=[np.round(np.median(c1[glazed_rows][:, i * 512:(i + 1) * 512].reshape(-1, 3), 0), 1).tolist() for i in range(4)],
                toneMipsAgainstShipped=tone_mips(c1, col), toneMipsAgainstRound1=tone_mips(c1, cr),
                shipped58A=mips(sx0, sy0, rough0), round1_63A=mips(sxr, syr, rr), round2=mips(sx1, sy1, r1map),
                roughGlazeMedian=round(float(np.median(r1map[glazed_rows]) / 255), 3),
                fleckTexelsShipped=int((rough0 - blur(rough0, 6) > p["fleckFloor"]).sum()), fleckTexelsAfter=int(((r1map - blur(r1map, 6)) * (v > stop + .01) > p["fleckFloor"]).sum()))


def main():
    package, shipped, r1 = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    which = sys.argv[4:] or ["coat", "glaze"]
    P = json.loads((package / "source/r2_params.json").read_text(encoding="utf8"))
    path = package / "measures.json"
    report = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    for name in which:
        key = dict(coat="Coat1035", glaze="Glaze1035")[name]
        chans = ("BaseColor", "ORM", "Normal")
        before = {c: sha(shipped / f"T_{key}_{c}.png") for c in chans}
        row = dict(coat=coat, glaze=glaze)[name](package, shipped, r1, P)
        row["shipped58ASHA256"] = before
        row["round1_63ASHA256"] = {c: sha(r1 / f"T_{key}_{c}.png") for c in chans}
        row["exportedSHA256"] = {c: sha(package / name / f"T_{key}_{c}.png") for c in chans}
        row["bytes"] = {c: dict(shipped58A=(shipped / f"T_{key}_{c}.png").stat().st_size, round1_63A=(r1 / f"T_{key}_{c}.png").stat().st_size, round2=(package / name / f"T_{key}_{c}.png").stat().st_size) for c in chans}
        assert before == {c: sha(shipped / f"T_{key}_{c}.png") for c in chans}
        report[name] = row
        print("MADE", name, json.dumps({k: v for k, v in row.items() if k in ("texels", "toneStepOnMask", "roughOnMask", "occlusionOnMask", "baseToneMean", "toneMipsAgainstShipped", "toneMipsAgainstRound1", "round2", "glazeLine", "thicknessMm", "mugWallToneStd", "wearKept", "tintAfterOnGlazedRows", "roughGlazeMedian")}, ensure_ascii=False))
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
