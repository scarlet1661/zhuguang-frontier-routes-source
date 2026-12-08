# ART-GP-007-P1 (Claude): CPU z-buffer rasteriser (numpy) for the two preview sheets - render() / to_image() / view() follow the frozen
# concept's source/gp007_common.py (copied, not imported), with per-triangle colours and an optional fixed frame.  Frame = Blender cm
# (+X forward, +Y port, +Z up, right-handed), so images are not mirrored; the assembled UE data are converted with (x, -y, z).
import math, os, json
import numpy as np
LIGHT = np.array([.45, -.55, .70]); LIGHT /= np.linalg.norm(LIGHT)
def view(name):
    if name == "side": return np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # from starboard, nose right
    if name == "top": return np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], float)        # from above, nose right, port up
    if name == "front": return np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)      # looking at the nose (port on the right)
    if name == "bottom": return np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)   # from below, nose right, starboard up
    t = np.array(name, float); t /= np.linalg.norm(t); up = np.array([0, 0, 1.0]) - t[2] * t; up /= np.linalg.norm(up); x = np.cross(up, t)
    return np.array([x, up, t])
def render(tris, R, scale, cols, frame=None, pad=12, cull=True):
    """tris (n,3,3), cols (n,3) 0..1; returns (rgb, coverage, depth, frame); frame = (umin, vmax, W, H) to share a frame.
    cull=True drops back faces (one-sided materials; holes would expose bad winding); cull=False for reference soups of mixed winding."""
    V = tris @ R.T; U, Vv, D = V[..., 0], V[..., 1], V[..., 2]
    if frame is None:
        umin, umax, vmin, vmax = U.min(), U.max(), Vv.min(), Vv.max()
        frame = (umin - pad / scale, vmax + pad / scale, int((umax - umin) * scale) + 2 * pad, int((vmax - vmin) * scale) + 2 * pad)
    umin, vmax, W, H = frame; X = (U - umin) * scale; Y = (vmax - Vv) * scale
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); ok = ln > 1e-12; n[ok] /= ln[ok, None]
    facing = ((n @ R[2]) > 0) if cull else np.ones(len(n), bool)                          # one-sided: back faces dropped (as the opaque one-sided materials)
    lam = .32 + .68 * np.clip(n @ LIGHT, 0, 1) * .85 + .15 * np.abs(n @ R[2]); zb = np.full((H, W), -np.inf); img = np.zeros((H, W, 3)); cov = np.zeros((H, W), bool)
    for i in np.nonzero(ok & facing)[0]:
        x, y, d = X[i], Y[i], D[i]; x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())), W - 1); y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())), H - 1)
        if x0 > x1 or y0 > y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12: continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; c = 1 - a - b
        m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
        if not m.any(): continue
        z = a * d[0] + b * d[1] + c * d[2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; w = m & (z > sub); sub[w] = z[w]
        img[y0:y1 + 1, x0:x1 + 1][w] = np.asarray(cols[i]) * lam[i]; cov[y0:y1 + 1, x0:x1 + 1] |= w
    return img, cov, zb, frame
def edges(zb, cov, scale_cm_px, thresh_cm=6.0):                                             # silhouette + depth-step lines for readable greybox shading
    e = np.zeros(cov.shape, bool); c = cov
    e[:, 1:] |= c[:, 1:] != c[:, :-1]; e[1:, :] |= c[1:, :] != c[:-1, :]
    z = np.where(cov, zb, -1e9)
    e[:, 1:] |= (np.abs(z[:, 1:] - z[:, :-1]) > thresh_cm) & c[:, 1:] & c[:, :-1]; e[1:, :] |= (np.abs(z[1:, :] - z[:-1, :]) > thresh_cm) & c[1:, :] & c[:-1, :]
    return e
def to_image(img, cov, bg=(246, 246, 242), lines=None, line_rgb=(40, 40, 40)):
    from PIL import Image
    out = np.empty(img.shape); out[:] = np.array(bg, float) / 255; out[cov] = img[cov]
    if lines is not None: out[lines] = np.array(line_rgb, float) / 255
    return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))
def project(p, R, scale, frame):
    umin, vmax, W, H = frame; q = np.asarray(p, float) @ R.T; return ((q[..., 0] - umin) * scale, (vmax - q[..., 1]) * scale)
def load_assembly(kit_out):
    """Assembled closed-pose triangles from the exported FBX + assembly.json, in the Blender render frame (cm)."""
    import sys; sys.path.insert(0, os.path.dirname(__file__)); from g007_fbx import component
    A = json.load(open(os.path.join(kit_out, "data", "assembly.json"), encoding="utf-8")); out = {}
    for cid, c in A["components"].items():
        m = component(os.path.join(kit_out, c["fbx"])); t = np.array(c["localTransform"]["translationCm"], float)
        Vue = m["vertices"] * [1, -1, 1] + t; Vb = Vue * [1, -1, 1]; out[cid] = (Vb[m["triangles"]], m["triMaterial"])
    return A, out
