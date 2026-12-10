"""Detail and layout maps for the H04 towel and books. Plain Python + numpy, no Blender.

python -B h04_textures.py <out dir> [scale]

scale 1 writes the delivery sizes; scale 0.25 writes a quick sample for checking first.
Every map is written with its colour space, physical repeat and thread sizes into textures.json.

Tangent-space normals are written for Unreal (DirectX convention: green points down the V axis).
The matching *_Height maps are what the Blender preview uses (bump), so the two never disagree on
which way green points.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

sys.dont_write_bytecode = True
import numpy as np

SEED = 20261210
# towel pattern in centimetres; h04_build.py reads the same numbers from textures.json
TOWEL_W, TOWEL_L = 40.0, 66.0
HEM = 1.5                    # folded hem at both short ends
STITCH_FROM_END = 1.2        # stitch row, measured from the short end
SELVEDGE = 0.5
STRIPES_U = (0.175, 0.825)   # where the two hard lines of the old towel were (ship Y -269 and -243)
STRIPE_W, STRIPE_LINE_W, STRIPE_LINE_GAP = 0.9, 0.2, 0.35
STITCH_LEN, STITCH_GAP, THREAD_W = 0.28, 0.07, 0.06
CREASES_U = (1 / 3, 2 / 3)   # the towel was folded in three along its length before it was hung


def srgb_to_byte(rgb):
    return np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)


def write_png(path, array):
    """array: (h, w) or (h, w, 3) uint8."""
    array = np.ascontiguousarray(array)
    h, w = array.shape[:2]
    kind = 0 if array.ndim == 2 else 2
    raw = b"".join(b"\x00" + array[row].tobytes() for row in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, kind, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def periodic_noise(rng, h, w, low, high):
    """Band-limited noise that tiles exactly. low/high are cycles across the tile."""
    spectrum = rng.normal(size=(h, w)) + 1j * rng.normal(size=(h, w))
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    radius = np.hypot(fy, fx)
    spectrum *= (radius >= low) & (radius <= high)
    field = np.fft.ifft2(spectrum).real
    return field / (np.abs(field).max() + 1e-12)


def normal_from_height(height_cm, cm_per_px_x, cm_per_px_y, wrap):
    """DirectX tangent normal (R right, G down, B out) from a height field in centimetres."""
    if wrap:
        dx = (np.roll(height_cm, -1, 1) - np.roll(height_cm, 1, 1)) / (2 * cm_per_px_x)
        dy = (np.roll(height_cm, -1, 0) - np.roll(height_cm, 1, 0)) / (2 * cm_per_px_y)
    else:
        dx = np.gradient(height_cm, axis=1) / cm_per_px_x
        dy = np.gradient(height_cm, axis=0) / cm_per_px_y      # rows run down the image = down V
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.clip(np.round((n * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)


def to_byte(field):
    return np.clip(np.round(field * 255), 0, 255).astype(np.uint8)


def orm(ao, rough):
    return np.dstack([to_byte(ao), to_byte(rough), np.zeros(ao.shape, np.uint8)])


def seam_error(image):
    """Mean absolute step across the wrap seams divided by the same step half a tile in, where the weave
    is at the same phase. 1.0 means the seam is no different from any other thread boundary."""
    a = image.astype(np.float64)
    h, w = a.shape[:2]
    inner = (np.abs(a[h // 2] - a[h // 2 - 1]).mean() + np.abs(a[:, w // 2] - a[:, w // 2 - 1]).mean()) / 2
    seam = (np.abs(a[0] - a[-1]).mean() + np.abs(a[:, 0] - a[:, -1]).mean()) / 2
    return float(seam / (inner + 1e-9))


def macro_variation(image, blocks=8):
    """Spread of block means over the mean: how much a single tile reads as a recognisable patch."""
    a = image.astype(np.float64)
    if a.ndim == 3:
        a = a.mean(2)
    h, w = a.shape
    means = a[:h - h % blocks, :w - w % blocks].reshape(blocks, h // blocks, blocks, w // blocks).mean((1, 3))
    return float(means.std() / (a.mean() + 1e-9))


def towel_weave(rng, size):
    """Waffle weave. Tile 4 x 4 cm, cell 0.5 cm, 8 yarns per cell (pitch 0.0625 cm)."""
    tile, cell, per_cell = 4.0, 0.5, 8
    y, x = np.mgrid[0:size, 0:size] / size * tile
    fx = (x / cell) % 1.0 - 0.5
    fy = (y / cell) % 1.0 - 0.5
    ridge = 2 * np.maximum(np.abs(fx), np.abs(fy))                 # 0 in the pocket, 1 on the ridge
    pocket = ridge ** 1.6
    along_y = np.abs(fx) > np.abs(fy)                              # warp floats show left and right of a pocket
    pitch = cell / per_cell
    across = np.where(along_y, x, y) / pitch
    along = np.where(along_y, y, x) / pitch
    crown = np.sqrt(np.clip(1 - (2 * (across % 1.0) - 1) ** 2, 0, 1))
    twist = 0.5 + 0.5 * np.sin(2 * np.pi * (along * 1.5 + across * 2.0))   # ply twist, 3 turns per 2 pitches
    fibre = periodic_noise(rng, size, size, size / 40, size / 5)
    height = 0.045 * pocket + 0.014 * crown + 0.003 * twist * crown + 0.0025 * fibre     # centimetres
    span = 0.045 + 0.014 + 0.003 + 0.0025
    ao = 0.62 + 0.38 * np.clip(height / span, 0, 1) ** 0.7
    rough = 0.93 - 0.07 * crown + 0.02 * fibre
    return dict(height=height, heightSpanCm=span, ao=ao, rough=np.clip(rough, 0, 1), tileCm=[tile, tile],
                yarnPitchCm=pitch, cellCm=cell)


def book_cloth(rng, size):
    """Coated bookcloth (buckram). Tile 2 x 2 cm, thread pitch 0.04 cm, plain weave."""
    tile, pitch = 2.0, 0.04
    y, x = np.mgrid[0:size, 0:size] / size * tile
    ix, iy = np.floor(x / pitch), np.floor(y / pitch)
    over = ((ix + iy) % 2) == 0                                     # warp over weft on a checker
    cx = np.sqrt(np.clip(1 - (2 * ((x / pitch) % 1.0) - 1) ** 2, 0, 1))
    cy = np.sqrt(np.clip(1 - (2 * ((y / pitch) % 1.0) - 1) ** 2, 0, 1))
    warp = cx * (0.55 + 0.45 * np.where(over, 1.0, 0.25) * cy)
    weft = cy * (0.55 + 0.45 * np.where(over, 0.25, 1.0) * cx)
    relief = np.maximum(warp, weft)
    coat = periodic_noise(rng, size, size, 2, size / 6)             # the starch filling is not perfectly even
    height = 0.0055 * relief + 0.0012 * coat
    span = 0.0055 + 0.0012
    ao = 0.8 + 0.2 * np.clip(height / span, 0, 1)
    rough = 0.66 - 0.10 * relief + 0.05 * coat
    return dict(height=height, heightSpanCm=span, ao=ao, rough=np.clip(rough, 0, 1), tileCm=[tile, tile],
                threadPitchCm=pitch)


def page_edge(rng, size):
    """Cut edge of a text block. Tile: 1 cm across the leaves (U) by 4 cm along the edge (V). Leaf 0.011 cm."""
    across, along, leaf = 1.0, 4.0, 1.0 / 90
    leaves = 90
    depth = rng.uniform(0.0, 1.0, leaves)                           # every leaf sits a hair in or out
    depth[rng.integers(0, leaves, 7)] = 0.0                         # a few leaves stand clearly back
    y, x = np.mgrid[0:size, 0:size] / size
    wander = 0.18 * periodic_noise(rng, size, size, 1, 5)           # leaves are not dead straight along the edge
    position = (x * leaves + wander) % leaves
    index = np.floor(position).astype(int) % leaves
    frac = position % 1.0
    rounded = np.sqrt(np.clip(1 - (2 * frac - 1) ** 2, 0, 1)) ** 0.5
    height = 0.0045 * rounded * (0.35 + 0.65 * depth[index])
    span = 0.0045
    ao = 0.7 + 0.3 * np.clip(height / span, 0, 1)
    rough = np.full_like(height, 0.92) - 0.04 * rounded
    return dict(height=height, heightSpanCm=span, ao=ao, rough=rough, tileCm=[across, along], leafCm=leaf)


def towel_layout(rng, width, height_px):
    """Unique map over the flat towel, U across the 40 cm width, V along the 66 cm length (V 0 = back hem end).
    Image row 0 is V = 1 (the front hem end)."""
    v, u = np.mgrid[0:height_px, 0:width]
    u = (u + 0.5) / width
    v = 1.0 - (v + 0.5) / height_px
    x, s = u * TOWEL_W, v * TOWEL_L
    end = np.minimum(s, TOWEL_L - s)                                # distance to the nearer short end
    side = np.minimum(x, TOWEL_W - x)
    base = np.array([0.672, 0.640, 0.565])                         # unbleached cotton, a touch lighter than mat_0019
    stripe = np.array([0.300, 0.368, 0.392])                       # mat_0018 lifted a little, woven in
    thread = np.array([0.735, 0.705, 0.630])
    colour = np.empty(x.shape + (3,))
    colour[:] = base
    relief = np.zeros_like(x)                                       # centimetres
    weave_mask = np.zeros_like(x)
    for centre in STRIPES_U:
        d = np.abs(x - centre * TOWEL_W)
        outward = np.sign(centre - 0.5)
        line_at = centre * TOWEL_W + outward * (STRIPE_W / 2 + STRIPE_LINE_GAP + STRIPE_LINE_W / 2)
        band = np.clip((STRIPE_W / 2 - d) / 0.04, 0, 1) + np.clip((STRIPE_LINE_W / 2 - np.abs(x - line_at)) / 0.04, 0, 1)
        band = np.clip(band, 0, 1)
        colour += band[..., None] * (stripe - colour)
        relief += 0.006 * band                                      # the coloured yarn is a heavier count
        weave_mask = np.maximum(weave_mask, band)
    # hems: second layer of cloth, a fold line at the very end, one row of lock stitch
    hem = np.clip((HEM - end) / 0.05, 0, 1)
    relief += 0.022 * hem
    fold = np.clip(1 - end / 0.12, 0, 1)
    relief -= 0.012 * fold ** 2
    along = x / (STITCH_LEN + STITCH_GAP)
    on_stitch = (along % 1.0) < STITCH_LEN / (STITCH_LEN + STITCH_GAP)
    row = np.clip((THREAD_W / 2 - np.abs(end - STITCH_FROM_END)) / 0.012, 0, 1)
    stitch = row * on_stitch
    pull = np.clip(1 - np.abs(end - STITCH_FROM_END) / 0.16, 0, 1) ** 2      # the row sinks into the cloth
    relief += -0.016 * pull + 0.020 * stitch
    colour += stitch[..., None] * (thread - colour)
    # selvedges: denser, a shade darker, a hair proud
    selvedge = np.clip((SELVEDGE - side) / 0.05, 0, 1)
    colour *= (1 - 0.045 * selvedge)[..., None]
    relief += 0.006 * selvedge
    # use: the lower front where hands are dried is a little greyer and smoother; the lengthwise
    # fold lines are slightly lighter where the nap has worn
    low = periodic_noise(rng, height_px, width, 1, 5)
    hands = np.exp(-((x - TOWEL_W * 0.52) / 11.0) ** 2) * np.exp(-((s - TOWEL_L * 0.80) / 9.0) ** 2)
    hands = np.clip(hands * (0.75 + 0.35 * low), 0, 1)
    colour *= (1 - 0.060 * hands)[..., None] * np.array([1.0, 0.995, 0.985])
    wash = periodic_noise(rng, height_px, width, 2, 12)
    colour *= (1 + 0.018 * wash)[..., None]
    crease = np.zeros_like(x)
    for centre in CREASES_U:
        crease = np.maximum(crease, np.exp(-((x - centre * TOWEL_W) / 0.22) ** 2))
    colour *= (1 + 0.035 * crease)[..., None]
    rough = 0.90 - 0.05 * hands - 0.03 * weave_mask + 0.02 * hem
    ao = 1.0 - 0.10 * pull - 0.06 * fold
    span_lo, span_hi = float(relief.min()), float(relief.max())
    return dict(colour=np.clip(colour, 0, 1), height=relief, heightRangeCm=[span_lo, span_hi],
                ao=np.clip(ao, 0, 1), rough=np.clip(rough, 0, 1))


def main():
    out = Path(sys.argv[1])
    scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    record = dict(scale=scale, seed=SEED, normalConvention="tangent space, DirectX/Unreal (green = -V)",
                  ormChannels="R ambient occlusion, G roughness, B metallic (0)", maps={}, sets={})

    def save(name, array, space, note):
        path = out / name
        write_png(path, array)
        record["maps"][name] = dict(colourSpace=space, pixels=[int(array.shape[1]), int(array.shape[0])], note=note,
                                    sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def tile_set(prefix, data, size, extra):
        tile = data["tileCm"]
        px = [tile[0] / size, tile[1] / size]
        span = data["heightSpanCm"]
        height8 = to_byte(data["height"] / span)
        normal = normal_from_height(data["height"], px[0], px[1], True)
        packed = orm(data["ao"], data["rough"])
        save(prefix + "_Normal.png", normal, "linear (non-colour)", "tiling")
        save(prefix + "_ORM.png", packed, "linear (non-colour)", "tiling")
        save(prefix + "_Height.png", height8, "linear (non-colour)", f"tiling; white = {span:.4f} cm above black")
        record["sets"][prefix] = dict(tiles=True, repeatCm=tile, cmPerPixel=px, heightSpanCm=span,
                                      seamStepOverInteriorStep=dict(height=seam_error(height8), normal=seam_error(normal),
                                                                    orm=seam_error(packed)),
                                      blockMeanSpreadOverMean=dict(height=macro_variation(height8), orm=macro_variation(packed[..., 1])),
                                      **extra)

    size = max(64, int(1024 * scale))
    weave = towel_weave(rng, size)
    tile_set("T_H04_TowelWeave", weave, size, dict(
        yarnPitchCm=weave["yarnPitchCm"], waffleCellCm=weave["cellCm"], pixelsPerYarn=weave["yarnPitchCm"] / (4.0 / size),
        use="towel, UV channel 0 (1 UV unit = 4 cm on the cloth)"))
    size = max(64, int(512 * scale))
    cloth = book_cloth(rng, size)
    tile_set("T_H04_BookCloth", cloth, size, dict(
        threadPitchCm=cloth["threadPitchCm"], pixelsPerThread=cloth["threadPitchCm"] / (2.0 / size),
        use="book covers, UV channel 0 (1 UV unit = 2 cm)"))
    edge = page_edge(rng, size)
    tile_set("T_H04_PageEdge", edge, size, dict(
        leafCm=edge["leafCm"], pixelsPerLeaf=edge["leafCm"] / (1.0 / size),
        use="page edges, UV channel 0 (U: 1 unit = 1 cm across the leaves, V: 1 unit = 4 cm along the edge)"))

    width, height_px = max(64, int(1024 * scale)), max(128, int(2048 * scale))
    layout = towel_layout(rng, width, height_px)
    px = [TOWEL_W / width, TOWEL_L / height_px]
    lo, hi = layout["heightRangeCm"]
    save("T_H04_TowelLayout_BaseColor.png", srgb_to_byte(layout["colour"]), "sRGB", "unique, not tiling")
    save("T_H04_TowelLayout_Normal.png", normal_from_height(layout["height"], px[0], px[1], False),
         "linear (non-colour)", "unique; blend over the weave normal")
    save("T_H04_TowelLayout_ORM.png", orm(layout["ao"], layout["rough"]), "linear (non-colour)",
         "unique; multiply AO with the weave AO, roughness replaces the weave average")
    save("T_H04_TowelLayout_Height.png", to_byte((layout["height"] - lo) / (hi - lo)), "linear (non-colour)",
         f"unique; black = {lo:.4f} cm, white = {hi:.4f} cm")
    record["sets"]["T_H04_TowelLayout"] = dict(
        tiles=False, coversCm=[TOWEL_W, TOWEL_L], cmPerPixel=px, heightRangeCm=[lo, hi],
        use="towel, UV channel 1 (0..1 over the flat towel; V 0 = back hem end, V 1 = front hem end)",
        towel=dict(widthCm=TOWEL_W, lengthCm=TOWEL_L, hemCm=HEM, stitchRowFromEndCm=STITCH_FROM_END, selvedgeCm=SELVEDGE,
                   stripesAtU=list(STRIPES_U), stripeWidthCm=STRIPE_W, stripeLineWidthCm=STRIPE_LINE_W,
                   stitchLengthCm=STITCH_LEN, stitchGapCm=STITCH_GAP, threadWidthCm=THREAD_W, creasesAtU=list(CREASES_U),
                   pixelsPerThreadWidth=THREAD_W / px[1], pixelsPerStitch=STITCH_LEN / px[0]))
    (out / "textures.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    for name, row in record["sets"].items():
        print(name, {k: v for k, v in row.items() if k not in ("towel", "use")})
    print("TEXTURES DONE", len(record["maps"]), "maps, scale", scale)


if __name__ == "__main__":
    main()
