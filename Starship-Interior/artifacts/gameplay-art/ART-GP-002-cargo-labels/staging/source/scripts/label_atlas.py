# ART-GP-002 / 005B formal cargo labels (Claude), per MAIN-163 contract revision 1 (SourceData/CargoLabels163/contract.json, read-only).
# Builds the ONE shared graphic atlas for the two label quads: P2 (26 x 9 cm) and P3 (30 x 20 cm), each for water / food / medicine /
# ore / parts and a neutral cell (unknown or mixed goods: grey band, empty icon cell). Every cell is the label face as the viewer sees
# it (u right, v up): dark plate, thin frame inside the edge margin, goods colour band (secondary cue only), the installed goods icon
# (white, re-rasterised from its SVG at the cell's own size) - and the text-safe area left as bare plate for Codex's runtime text. No
# Chinese, no units, no state is baked. Cells are drawn 4x and box-filtered (no ringing into the blank text area), then padded by
# edge replication (mip padding) inside 32 px gutters.
# Writes T_CargoLabel_Atlas_BC.png (sRGB, opaque) and uv-table.json (cell rects in pixels and UE UV, zone rects, QA results).
# Usage: python label_atlas.py <contract.json> <svg dir water/food/medicine/ore> <svg dir parts> <out textures dir> <out data dir>
import sys, os, json, re, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
CONTRACT, SVG_A, SVG_PARTS, OUT_TEX, OUT_DATA = sys.argv[1:6]
C = json.load(open(CONTRACT, encoding="utf-8")); LAY = C["layouts"]
os.makedirs(OUT_TEX, exist_ok=True); os.makedirs(OUT_DATA, exist_ok=True)
PX, SS, G, ATLAS = 20, 4, 32, 2048                                   # px per cm, supersampling, gutter, atlas size
GOODS = ["water", "food", "medicine", "ore", "parts", "neutral"]
PLATE, FRAME, INK = (14, 34, 38), (52, 74, 78), (226, 238, 234)       # sRGB
BAND = {"water": (70, 150, 220), "food": (112, 176, 72), "medicine": (226, 92, 92), "ore": (186, 112, 64), "parts": (232, 172, 46),
        "neutral": (128, 136, 140)}
FRAME_IN, FRAME_W = .10, .15                                         # cm: frame line inside the edge margin (0.35)
SVG = {g: os.path.join(SVG_PARTS if g == "parts" else SVG_A, "good_%s.svg" % g) for g in GOODS if g != "neutral"}
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
# ---------------- minimal SVG rasteriser for the icon subset (24-unit grid, round caps / joins: stroke = polyline (+) disc) ----------
def nums(s): return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s)]
def attrs(tag): return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
def svg_ops(path):
    t = open(path, encoding="utf-8").read(); root = attrs(re.search(r"<svg[^>]*>", t).group(0)); ops = []
    for m in re.finditer(r"<(polygon|polyline|line|circle)\b([^>]*)>", t):
        kind, a = m.group(1), attrs(m.group(0))
        fill = a.get("fill", root.get("fill", "none")); stroke = a.get("stroke", root.get("stroke", "none")); w = float(a.get("stroke-width", root.get("stroke-width", "1")))
        if kind in ("polygon", "polyline"): p = nums(a["points"]); pts = list(zip(p[0::2], p[1::2])); closed = kind == "polygon"
        elif kind == "line": pts = [(float(a["x1"]), float(a["y1"])), (float(a["x2"]), float(a["y2"]))]; closed = False
        else: pts = [(float(a["cx"]), float(a["cy"]), float(a["r"]))]; closed = True
        ops.append({"kind": kind, "pts": pts, "closed": closed, "fill": fill != "none", "stroke": stroke != "none", "w": w})
    return ops
def raster_icon(path, size):
    """Alpha mask (size x size) of the SVG's 24-unit viewBox, drawn SS x and box-filtered."""
    N = size * SS; k = N / 24.0; m = Image.new("L", (N, N), 0); d = ImageDraw.Draw(m)
    for op in svg_ops(path):
        if op["kind"] == "circle":
            cx, cy, r = op["pts"][0]
            if op["stroke"]:                                         # ring = disc(r + w/2) minus disc(r - w/2)
                ring = Image.new("L", (N, N), 0); dr = ImageDraw.Draw(ring); ro, ri = (r + op["w"] / 2) * k, (r - op["w"] / 2) * k
                dr.ellipse([cx * k - ro, cy * k - ro, cx * k + ro, cy * k + ro], fill=255); dr.ellipse([cx * k - ri, cy * k - ri, cx * k + ri, cy * k + ri], fill=0)
                m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(ring))); d = ImageDraw.Draw(m)
            if op["fill"]: d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=255)
            continue
        P = [(x * k, y * k) for x, y in op["pts"]]
        if op["fill"]: d.polygon(P, fill=255)
        if op["stroke"]:
            hw = op["w"] / 2 * k; segs = list(zip(P, P[1:] + ([P[0]] if op["closed"] else [])))
            for (x0, y0), (x1, y1) in segs:
                L = math.hypot(x1 - x0, y1 - y0)
                if L > 0:
                    nx, ny = -(y1 - y0) / L * hw, (x1 - x0) / L * hw
                    d.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill=255)
            for x, y in P: d.ellipse([x - hw, y - hw, x + hw, y + hw], fill=255)
    return m.resize((size, size), Image.BOX)
# ---------------- one label cell ----------------
def cell(kind, good):
    L = LAY[kind]; Wc, Hc = L["size"]; Wp, Hp = int(round(Wc * PX)), int(round(Hc * PX)); N = PX * SS
    def P(u, v): return ((u + Wc / 2) * N, (Hc / 2 - v) * N)                     # label-local cm -> supersampled px
    im = Image.new("RGB", (Wp * SS, Hp * SS), PLATE); d = ImageDraw.Draw(im)
    a, b = FRAME_IN, FRAME_IN + FRAME_W                                             # frame ring inside the edge margin
    d.rectangle([P(-Wc / 2 + a, Hc / 2 - a), P(Wc / 2 - a, -Hc / 2 + a)], fill=FRAME); d.rectangle([P(-Wc / 2 + b, Hc / 2 - b), P(Wc / 2 - b, -Hc / 2 + b)], fill=PLATE)
    cb = L["colourBand"]; d.rectangle([P(cb["u"][0], cb["v"][1]), P(cb["u"][1], cb["v"][0])], fill=BAND[good])
    im = im.resize((Wp, Hp), Image.BOX)                                             # plate, frame, band
    ic = L["iconCell"]
    if good != "neutral":
        size = int(round((ic["u"][1] - ic["u"][0]) * PX)); mask = raster_icon(SVG[good], size)
        x0, y0 = int(round((ic["u"][0] + Wc / 2) * PX)), int(round((Hc / 2 - ic["v"][1]) * PX))
        im.paste(Image.new("RGB", (size, size), INK), (x0, y0), mask)
    return im
# ---------------- atlas ----------------
atlas = Image.new("RGB", (ATLAS, ATLAS), PLATE); table = {"atlas": "T_CargoLabel_Atlas_BC.png", "size_px": [ATLAS, ATLAS], "pxPerCm": PX, "gutter_px": G,
         "uvConvention": "UE texture UV: origin top-left, u right, v down. Quad UV0: (0,0) = the label's top-left as the viewer sees it, (1,1) = bottom-right.",
         "sampling": "AtlasUV = cell.uv[0:2] + UV0 * (cell.uv[2:4] - cell.uv[0:2]); pass the cell's uv rect per label (e.g. Custom Primitive Data), one material",
         "colours_sRGB": {"plate": PLATE, "frame": FRAME, "icon": INK, "bands": BAND}, "cells": {}, "qa": {}}
SLOT = {"P3": (600 + 2 * G, 400 + 2 * G), "P2": (520 + 2 * G, 180 + 2 * G)}
def origin(kind, i):
    if kind == "P3": return (i % 2) * SLOT["P3"][0] + G, (i // 2) * SLOT["P3"][1] + G
    return 2 * SLOT["P3"][0] + G, i * SLOT["P2"][1] + G
qa_ok = True
for kind in ("P2", "P3"):
    L = LAY[kind]; Wc, Hc = L["size"]
    for i, good in enumerate(GOODS):
        im = cell(kind, good); x0, y0 = origin(kind, i); A = np.asarray(im)
        pad = np.pad(A, ((G, G), (G, G), (0, 0)), mode="edge"); atlas.paste(Image.fromarray(pad), (x0 - G, y0 - G))
        w, h = im.size
        def zr(z):                                                                   # label-local zone -> atlas px rect [x0, y0, x1, y1)
            return [x0 + int(round((z["u"][0] + Wc / 2) * PX)), y0 + int(round((Hc / 2 - z["v"][1]) * PX)),
                    x0 + int(round((z["u"][1] + Wc / 2) * PX)), y0 + int(round((Hc / 2 - z["v"][0]) * PX))]
        zones = {k: zr(L[k]) for k in ("colourBand", "iconCell", "textSafe")}
        key = "%s.%s" % (kind, good)
        table["cells"][key] = {"kind": kind, "good": good, "iconKey": None if good == "neutral" else "good." + good,
                               "rect_px": [x0, y0, x0 + w, y0 + h], "uv": [round(x0 / ATLAS, 6), round(y0 / ATLAS, 6), round((x0 + w) / ATLAS, 6), round((y0 + h) / ATLAS, 6)],
                               "size_cm": [Wc, Hc], "zones_px": zones}
        # QA: blank text area = bare plate; icon ink only inside the icon cell; band colour where the band is
        tz = zones["textSafe"]; T = np.asarray(atlas)[tz[1]:tz[3], tz[0]:tz[2]].reshape(-1, 3)
        text_clean = bool((T == np.array(PLATE)).all())
        ink = (np.abs(A.astype(int) - np.array(INK)).sum(2) < 120)                  # icon-coloured pixels in this cell
        ys, xs = np.nonzero(ink); iz = [v - o for v, o in zip(zones["iconCell"], (x0, y0, x0, y0))]
        ink_inside = bool(len(xs) == 0 or (xs.min() >= iz[0] and xs.max() < iz[2] and ys.min() >= iz[1] and ys.max() < iz[3]))
        bz = zones["colourBand"]; Bm = np.asarray(atlas)[bz[1] + 2:bz[3] - 2, bz[0] + 1:bz[2] - 1].reshape(-1, 3)
        band_ok = bool((np.abs(Bm.astype(int) - np.array(BAND[good])).max() <= 1))
        q = {"textAreaBarePlate": text_clean, "iconInkInsideIconCell": ink_inside, "iconInkPixels": int(len(xs)), "bandColour": band_ok}
        if good == "neutral": q["iconCellEmpty"] = bool(len(xs) == 0)
        table["qa"][key] = q; qa_ok &= all(v for k, v in q.items() if k != "iconInkPixels")
atlas.save(os.path.join(OUT_TEX, "T_CargoLabel_Atlas_BC.png"), optimize=True)
# mip padding check: every gutter pixel equals its nearest cell edge pixel (so mips 1-5 never mix neighbouring cells)
A = np.asarray(atlas); gut_ok = True
for key, c in table["cells"].items():
    x0, y0, x1, y1 = c["rect_px"]
    gut_ok &= bool((A[y0 - G:y0, x0:x1] == A[y0, x0:x1]).all() and (A[y1:y1 + G, x0:x1] == A[y1 - 1, x0:x1]).all()
                   and (A[y0:y1, x0 - G:x0] == A[y0:y1, x0:x0 + 1]).all() and (A[y0:y1, x1:x1 + G] == A[y0:y1, x1 - 1:x1]).all())
table["qaSummary"] = {"allCellsPass": bool(qa_ok), "gutterEdgeReplicated": gut_ok, "cells": len(table["cells"])}
table["iconSources"] = {g: {"svg": os.path.basename(p), "from": "ART-GP-source-fix-main148" if g == "parts" else "ART-GP-002", "sha256": sha(p)} for g, p in SVG.items()}
table["atlasSha256"] = sha(os.path.join(OUT_TEX, "T_CargoLabel_Atlas_BC.png")); table["contractRevision"] = C["revision"]; table["contractSha256"] = sha(CONTRACT)
json.dump(table, open(os.path.join(OUT_DATA, "uv-table.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ATLAS_OK", table["qaSummary"], {k: v for k, v in table["qa"].items() if not all(x for kk, x in v.items() if kk != "iconInkPixels")})
