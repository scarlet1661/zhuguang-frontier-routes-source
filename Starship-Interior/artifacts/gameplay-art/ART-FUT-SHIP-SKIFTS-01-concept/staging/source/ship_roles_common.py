# ART-FUT-SHIP-ROLES-01 (Claude, concept): shared pieces for the role-silhouette boards - the ship registry (existing ships from read-only
# triangle dumps, reserve ships from ship_roles_models), colours, CPU orthographic / oblique rendering via gp007_common, masks and text helpers.
# Usage of every board script: python <script> <batch dir> <game root> <font ttf>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import ship_roles_models as M
from gp007_common import render, view, to_image, TAGCOL
BG = (246, 246, 242); INK = (34, 38, 44); SUB = (96, 102, 110); RULE = (200, 200, 194); WARN = (190, 60, 40); OK = (40, 130, 70)
def paths(batch, root):
    ga = os.path.join(root, "Starship-Interior", "artifacts", "gameplay-art")
    return {"k01_npz": os.path.join(ga, "ART-FUT-TRANSIT-01-concept", "work", "k01_tris.npz"), "k01_json": os.path.join(ga, "ART-FUT-TRANSIT-01-concept", "work", "k01.json"),
            "c03_npz": os.path.join(batch, "work", "c03v21_tris.npz"), "c03_json": os.path.join(batch, "work", "c03v21.json"),
            "s02_npz": os.path.join(batch, "work", "s02_tris.npz"), "s02_json": os.path.join(batch, "work", "s02.json"), "out": os.path.join(batch, "work", "out")}
GLASS, NOZ = (60, 70, 82), (88, 88, 88)
def palette(base, extra=None):
    d = {t: base for t in ("hull", "armour", "citadel", "sensor", "maint", "hardpoint", "propulsion", "habitat", "observe", "array", "probe", "sample", "crew", "bridge",
                           "workshop", "cradle", "boom", "passenger", "lifeboat", "cooling", "power", "weapon")}
    d.update({"canopy": GLASS, "nozzle": NOZ}); d.update(extra or {}); return d
# zone colours for the role boards (callouts, not paint schemes)
ZONE = {"hull": (196, 198, 200), "armour": (132, 140, 154), "citadel": (96, 140, 200), "canopy": GLASS, "sensor": (50, 120, 200), "maint": (40, 160, 140),
        "hardpoint": (205, 60, 50), "propulsion": (214, 120, 40), "nozzle": NOZ, "habitat": (196, 200, 150), "observe": (80, 180, 215), "array": (226, 168, 36),
        "probe": (180, 70, 150), "sample": (110, 165, 55), "crew": (170, 176, 184), "bridge": (120, 136, 160), "workshop": (190, 158, 96), "cradle": (204, 136, 56),
        "boom": (216, 184, 30), "passenger": (232, 232, 228), "lifeboat": (236, 116, 36)}
def ships(P):
    """Light-class lineup entries, nose-aligned. dims: 'measured' (export / blockout) or 'assumed' (proportion assumption)."""
    sh, ts = M.soup(M.shrike()); als, tas = M.soup(M.albatross("stowed")); ald, tad = M.soup(M.albatross("deployed")); gi, tg = M.soup(M.interceptor(guns="stowed"))
    return [
        {"key": "S02", "name": "雨燕 S-02", "role": "高速快递", "status": "阶段7A第二 · 概念v1已确认", "dims": "measured", "src": "swift-s02.blend 集合 S02（只读）",
         "tris": M.dumped(P["s02_npz"], P["s02_json"], ("S02",)), "tags": None, "col": {"hull": (128, 142, 156)}, "family": True, "existing": True},
        {"key": "K01", "name": "红隼 K-01", "role": "通用运输 · 现有唯一主角", "status": "现有 · 维护优先", "dims": "measured", "src": "KestrelExterior.blend 导出集合（只读）",
         "tris": M.k01(P["k01_npz"], P["k01_json"]), "tags": None, "col": {"hull": (120, 134, 148)}, "family": True, "existing": True},
        {"key": "C03", "name": "雪鸮 C-03", "role": "冷链专运", "status": "阶段7A第一 · 概念v2已确认", "dims": "measured", "src": "snowowl-c03-v2.1.blend 集合 C03v2（只读）",
         "tris": M.dumped(P["c03_npz"], P["c03_json"], ("C03v2",)), "tags": None, "col": {"hull": (204, 208, 206)}, "family": True, "existing": True},
        {"key": "SHRIKE", "name": "伯劳 E-04（暂名）", "role": "轻型护航", "status": "阶段7 · 等战斗合同", "dims": "assumed", "src": "本包比例研究体",
         "tris": sh, "tags": ts, "col": palette((100, 110, 124)), "family": True, "existing": False},
        {"key": "ALB_S", "name": "信天翁 X-05（暂名）· 收拢", "role": "远程勘探 · 进港 / 着陆态", "status": "阶段7 · 等测绘小样", "dims": "assumed", "src": "本包比例研究体",
         "tris": als, "tags": tas, "col": palette((176, 184, 192), {"array": (196, 160, 70)}), "family": True, "existing": False},
        {"key": "ALB_D", "name": "信天翁 X-05 · 展开", "role": "远程勘探 · 勘测态", "status": "阶段7 · 等测绘小样", "dims": "assumed", "src": "本包比例研究体",
         "tris": ald, "tags": tad, "col": palette((176, 184, 192), {"array": (196, 160, 70)}), "family": True, "existing": False, "views": ("top", "front")},
        {"key": "GP007", "name": "对手截击艇（ART-GP-007 r1）", "role": "敌方参照 · 非本族", "status": "阶段4 · 概念r1（炮舱收起）", "dims": "assumed", "src": "GP-007 gp007_common.interceptor()",
         "tris": gi, "tags": tg, "col": TAGCOL, "family": False, "existing": True}]
def extent(T):
    lo, hi = M.bounds(T); return lo, hi, hi - lo
def shaded(T, tags, col, v, s, pad=10):
    img, cov, zb, fr = render(T, view(v), s, tags=tags, colours=col, pad=pad); return to_image(img, cov, BG), cov, fr
def proj(v, fr, s, p):
    q = view(v) @ np.asarray(p, float); umin, vmax, W, H = fr; return ((q[0] - umin) * s, (vmax - q[1]) * s)
def mask(T, v, s):
    """Coverage mask cropped to its bounding box (bool HxW) at s px/m."""
    _, cov, _, _ = render(T, view(v), s, pad=2); ys, xs = np.nonzero(cov); return cov[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def shrink(m, f):
    """Area-average a boolean mask by factor f (<1), threshold 0.5 -> bool."""
    im = Image.fromarray((m * 255).astype(np.uint8)); w, h = max(1, round(m.shape[1] * f)), max(1, round(m.shape[0] * f))
    return np.asarray(im.resize((w, h), Image.BOX), np.float64) / 255 >= 0.5
def place(m, W, H, v):
    c = np.zeros((H, W), bool); h, w = m.shape; y0 = (H - h) // 2
    x0 = W - w if v in ("side", "top") else (W - w) // 2           # side / top: nose right-aligned; front: centred
    c[y0:y0 + h, x0:x0 + w] = m; return c
def iou_d(a, b, v):
    H, W = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1]); A, B = place(a, W, H, v), place(b, W, H, v)
    u = int((A | B).sum()); return float(1.0 - (int((A & B).sum()) / u if u else 1.0))
# ---------------------------------------------------------------- text
_F = {}
def font(path, size):
    if (path, size) not in _F: _F[(path, size)] = ImageFont.truetype(path, size)
    return _F[(path, size)]
def wrap(d, text, f, width):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for ch in para:
            if d.textlength(cur + ch, font=f) > width and cur: lines.append(cur); cur = ch
            else: cur += ch
        lines.append(cur)
    return lines
def para(d, xy, text, f, width, fill=INK, gap=6):
    x, y = xy
    for ln in wrap(d, text, f, width): d.text((x, y), ln, font=f, fill=fill); y += f.size + gap
    return y
def dashed(d, p0, p1, fill, width=2, dash=8, gap=6):
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0)
    if L == 0: return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L; t = 0.0
    while t < L:
        e = min(t + dash, L); d.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * e, y0 + uy * e)], fill=fill, width=width); t = e + gap
def dashed_poly(d, pts, fill, width=2, close=True):
    n = len(pts)
    for i in range(n if close else n - 1): dashed(d, pts[i], pts[(i + 1) % n], fill, width)
def badge(d, xy, n, f, fill=INK, r=12):
    x, y = xy; d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=(255, 255, 255), width=2)
    t = str(n); w = d.textlength(t, font=f); d.text((x - w / 2, y - f.size / 2 - 2), t, font=f, fill=(255, 255, 255))
def scalebar(d, x, y, s, f, metres=10, fill=SUB):
    d.line([(x, y), (x + metres * s, y)], fill=fill, width=2)
    for k in range(metres + 1): d.line([(x + k * s, y - (5 if k % 5 == 0 else 3)), (x + k * s, y)], fill=fill, width=1)
    d.text((x + metres * s + 6, y - f.size + 2), "%d m" % metres, font=f, fill=fill)
def setup():
    sys.dont_write_bytecode = True
    batch, root, fnt = sys.argv[1:4]; P = paths(batch, root); os.makedirs(os.path.join(P["out"], "boards"), exist_ok=True); os.makedirs(os.path.join(P["out"], "data"), exist_ok=True)
    return batch, root, fnt, P
