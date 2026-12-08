# ART-GP-007 (Claude, concept): shared pieces for the interceptor boards - the proportion model of the opponent interceptor (lofts and
# extrusions only, a concept to compare silhouettes, NOT an installable mesh: no collision, no sockets, no LOD), the real K-01 triangles
# (read-only dump made for ART-FUT-TRANSIT-01) and a small CPU z-buffer rasteriser (numpy) for orthographic / oblique views.
# World frame = Blender metres of the K-01 source: x starboard, y forward (nose +y), z up.
import os, json, math
import numpy as np
# ---------------------------------------------------------------- primitives -> triangle soups tagged with a component class
def octa(w, h, cx=0.0, cz=0.0, ch=0.28):                 # chamfered rectangle section in (x, z), counter-clockwise
    a, b, c = w / 2, h / 2, min(w, h) * ch
    return [(cx - a + c, cz - b), (cx + a - c, cz - b), (cx + a, cz - b + c), (cx + a, cz + b - c), (cx + a - c, cz + b), (cx - a + c, cz + b), (cx - a, cz + b - c), (cx - a, cz - b + c)]
def rect(x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
def _cap_sides(A, B):
    n, t = len(A), []
    for i in range(n): j = (i + 1) % n; t += [(A[i], A[j], B[j]), (A[i], B[j], B[i])]
    for i in range(1, n - 1): t += [(A[0], A[i], A[i + 1]), (B[0], B[i + 1], B[i])]
    return t
def loft(y0, s0, y1, s1): return _cap_sides([(x, y0, z) for x, z in s0], [(x, y1, z) for x, z in s1])          # sections in (x, z) at two y
def ext_x(poly_yz, x0, x1): return _cap_sides([(x0, y, z) for y, z in poly_yz], [(x1, y, z) for y, z in poly_yz])  # plate across x
def ext_z(poly_xy, z0, z1): return _cap_sides([(x, y, z0) for x, y in poly_xy], [(x, y, z1) for x, y in poly_xy])  # plate across z
def mirror_x(t): return [tuple((-p[0], p[1], p[2]) for p in tri) for tri in t]
COMPONENTS = ("propulsion", "sensor", "power", "cooling", "weapon")
def interceptor(guns="deployed", damage=None):
    """Parts as {name: (tag, triangles)}. guns: 'stowed' | 'deployed'. damage: None | 'damaged' | 'disabled' (shape changes only)."""
    P = {}
    def add(name, tag, tris, both=False):
        P[name] = (tag, tris + (mirror_x(tris) if both else []))
    add("fuselage", "hull", loft(-6.0, octa(2.4, 1.8, cz=.9), 3.0, octa(2.4, 1.8, cz=.9)))
    add("forebody", "hull", loft(3.0, octa(2.4, 1.8, cz=.9), 5.5, octa(1.8, 1.4, cz=.85)))
    add("nose", "hull", loft(5.5, octa(1.8, 1.4, cz=.85), 8.5, octa(.55, .42, cz=.78)))
    add("canopy", "canopy", loft(2.8, [(-.62, 1.79), (.62, 1.79), (.46, 2.16), (-.46, 2.16)], 5.0, [(-.52, 1.55), (.52, 1.55), (.22, 1.72), (-.22, 1.72)]))
    add("reactor_hump", "power", loft(-1.8, [(-.82, 1.75), (.82, 1.75), (.6, 2.36), (-.6, 2.36)], 1.6, [(-.82, 1.75), (.82, 1.75), (.6, 2.36), (-.6, 2.36)]))
    fin = [(-4.4, 1.8), (-1.2, 1.8), (-3.4, 3.3), (-4.6, 3.3)] if damage != "disabled" else [(-4.4, 1.8), (-1.2, 1.8), (-2.5, 2.45), (-4.5, 2.45)]
    add("sensor_fin", "sensor", ext_x(fin, -.12, .12))
    add("main_drive", "propulsion", loft(-8.5, octa(2.0, 1.9, cz=.9), -6.0, octa(2.2, 1.8, cz=.9)))
    add("main_nozzle", "nozzle", loft(-8.85, octa(1.45, 1.35, cz=.9), -8.5, octa(1.7, 1.6, cz=.9)))
    add("pylon", "hull", ext_z([(1.1, -6.6), (3.7, -7.0), (3.7, -4.0), (1.1, -2.6)], .75, 1.05), both=True)
    rad = []
    for xc in (2.0, 2.9): rad += ext_x([(-6.5, 1.05), (-3.9, 1.05), (-4.3, 1.95), (-6.1, 1.95)], xc - .05, xc + .05)
    add("radiators", "cooling", rad, both=True)
    pod = loft(-8.0, octa(1.2, 1.2, cx=4.2, cz=.9), -1.5, octa(1.2, 1.2, cx=4.2, cz=.9))
    cap = loft(-1.5, octa(1.2, 1.2, cx=4.2, cz=.9), -.3, octa(.55, .55, cx=4.2, cz=.9))
    noz = loft(-8.4, octa(.9, .9, cx=4.2, cz=.9), -8.0, octa(1.05, 1.05, cx=4.2, cz=.9))
    add("pod_S", "propulsion", pod); add("pod_P", "propulsion", mirror_x(pod)); add("pod_nozzles", "nozzle", noz, both=True)
    add("pod_cap_S", "propulsion", cap)
    if damage is None: add("pod_cap_P", "propulsion", mirror_x(cap))      # damaged / disabled: the port pod's intake cap is shot away (shape cue)
    add("gun_bay", "weapon", loft(2.6, rect(-.6, .6, -.45, .05), 6.2, rect(-.5, .5, -.32, .05)))
    if guns == "deployed":
        b = []
        for xc in (-.3, .3): b += loft(6.2, rect(xc - .07, xc + .07, -.3, -.16), 7.6, rect(xc - .06, xc + .06, -.29, -.17))
        add("gun_barrels", "weapon", b)
        add("bay_doors", "weapon", ext_x([(5.4, -.32), (6.2, -.32), (6.2, -.62), (5.6, -.55)], -.52, -.46) + ext_x([(5.4, -.32), (6.2, -.32), (6.2, -.62), (5.6, -.55)], .46, .52))
    return P
def soup(parts):
    tris, tags = [], []
    for name, (tag, t) in parts.items(): tris += t; tags += [tag] * len(t)
    return np.array(tris, np.float64), np.array(tags)
# ---------------------------------------------------------------- K-01 (read-only dump; export collections only)
KEEP = ("02 Exterior P2 - export", "05 Drives P4a - export")
def k01(npz, js):
    T = np.load(npz)["tris"].astype(np.float64); OB = json.load(open(js, encoding="utf-8"))["objects"]; sel, k = [], 0
    for o in OB:
        if o["collections"][0] in KEEP: sel.append(np.arange(k, k + o["triangles"]))
        k += o["triangles"]
    assert k == len(T); return T[np.concatenate(sel)]
# ---------------------------------------------------------------- views and rasteriser
def view(name):
    if name == "side": return np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)     # from starboard, nose right
    if name == "top": return np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)     # from above, nose right, port up
    if name == "front": return np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)   # looking at the nose
    if name == "rear": return np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    t = np.array(name, float); t /= np.linalg.norm(t); up = np.array([0, 0, 1.0]) - t[2] * t; up /= np.linalg.norm(up); x = np.cross(up, t)
    return np.array([x, up, t])                                                         # oblique: toward-viewer vector given
LIGHT = np.array([.45, .55, .70]); LIGHT /= np.linalg.norm(LIGHT)
def render(tris, R, scale, tags=None, frame=None, pad=12, colours=None):
    """Returns (rgb float HxWx3 or None, coverage mask, depth, frame). frame = (umin, vmax, W, H) to share a frame between renders."""
    V = tris @ R.T; U, Vv, D = V[..., 0], V[..., 1], V[..., 2]
    if frame is None:
        umin, umax, vmin, vmax = U.min(), U.max(), Vv.min(), Vv.max()
        frame = (umin - pad / scale, vmax + pad / scale, int((umax - umin) * scale) + 2 * pad, int((vmax - vmin) * scale) + 2 * pad)
    umin, vmax, W, H = frame; X = (U - umin) * scale; Y = (vmax - Vv) * scale
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); ok = ln > 1e-12; n[ok] /= ln[ok, None]
    lam = .30 + .70 * np.abs(n @ LIGHT); zb = np.full((H, W), -np.inf); img = np.zeros((H, W, 3)); cov = np.zeros((H, W), bool)
    for i in np.nonzero(ok)[0]:
        x, y, d = X[i], Y[i], D[i]; x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())), W - 1); y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())), H - 1)
        if x0 > x1 or y0 > y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12: continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; c = 1 - a - b
        m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
        if not m.any(): continue
        z = a * d[0] + b * d[1] + c * d[2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; w = m & (z > sub); sub[w] = z[w]
        if colours is not None:
            col = np.array(colours[tags[i]] if tags is not None else colours["hull"], float) / 255; img[y0:y1 + 1, x0:x1 + 1][w] = col * lam[i]
        cov[y0:y1 + 1, x0:x1 + 1] |= m
    return (img if colours is not None else None), cov, zb, frame
def to_image(img, cov, bg=(246, 246, 242)):
    from PIL import Image
    out = np.empty(img.shape); out[:] = np.array(bg, float) / 255; out[cov] = img[cov]
    return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))
TAGCOL = {"hull": (182, 178, 168), "canopy": (88, 104, 118), "power": (182, 178, 168), "sensor": (182, 178, 168), "propulsion": (182, 178, 168),
          "nozzle": (92, 90, 88), "cooling": (182, 178, 168), "weapon": (182, 178, 168)}            # warm grey: 旧式可靠 language, one colour for all parts
COMPCOL = {"hull": (200, 200, 196), "canopy": (120, 130, 140), "nozzle": (110, 110, 110), "propulsion": (214, 120, 40), "sensor": (60, 130, 200),
           "power": (190, 70, 150), "cooling": (40, 160, 140), "weapon": (200, 60, 50)}              # component map colours (board callouts only)
K01COL = {"hull": (120, 134, 148)}                                                                   # K-01 blue-grey (成熟现役)
