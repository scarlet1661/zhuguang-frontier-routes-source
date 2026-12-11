"""Rasterises the model into the UV space of Basin1032 and Glaze1035: ship position and normal for every texel.

blender <baseline .blend> --python finish_raster.py -- <out npz>          (read only)

Basin1032 (one mesh): 1024 x 1024, ship cm. Glaze1035 (atlas 2048 x 768): 1024 x 384; objects that share an island are
the same shape, so one of each island is drawn; position is kept relative to the piece's own axis: radius from the
vertical axis through its bounding-box centre, height above its lowest point, and its full height.
"""
import sys
import bpy
import numpy as np

def raster(P, N, T, w, h, pos, nor, cover, extra=None, ex=None, top=False):
    for p, n, t in zip(P, N, T):
        x, y = t[:, 0] * w - .5, t[:, 1] * h - .5
        x0, x1 = int(np.floor(x.min())), int(np.ceil(x.max())); y0, y1 = int(np.floor(y.min())), int(np.ceil(y.max()))
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-12:
            continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        c = 1 - a - b
        m = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
        if top:                                                  # the sheet's two faces share texels: keep the upper one
            zi = a * p[0][2] + b * p[1][2] + c * p[2][2]
            m &= ~cover[gy, gx] | (zi > pos[gy, gx, 2])
        if not m.any():
            continue
        yy, xx = gy[m], gx[m]
        pos[yy, xx] = a[m][:, None] * p[0] + b[m][:, None] * p[1] + c[m][:, None] * p[2]
        nor[yy, xx] = a[m][:, None] * n[0] + b[m][:, None] * n[1] + c[m][:, None] * n[2]
        cover[yy, xx] = True
        if extra is not None:
            extra[yy, xx] = ex

def tris_of(ob, key):
    me = ob.data
    me.calc_loop_triangles()
    idx = [i for i, m in enumerate(me.materials) if m and (m.name == key or m.name.startswith(key + "."))]
    co = np.array([tuple(ob.matrix_world @ v.co) for v in me.vertices]) * [1, -1, 1]
    rot = np.array(ob.matrix_world.to_3x3().inverted().transposed())
    uv = np.array([tuple(d.uv) for d in me.uv_layers.active.data])
    P, N, T = [], [], []
    for t in me.loop_triangles:
        if t.material_index in idx:
            P.append(co[list(t.vertices)])
            N.append([(rot @ np.array(nn)) * [1, -1, 1] for nn in t.split_normals])
            T.append(uv[list(t.loops)])
    return np.array(P), np.array(N), np.array(T), co

out = {}
ob = bpy.data.objects["H06 | Scullery | drainboard"]
P, N, T, co = tris_of(ob, "Basin1032")
w = h = 1024
pos, nor, cover = np.zeros((h, w, 3), "f4"), np.zeros((h, w, 3), "f4"), np.zeros((h, w), bool)
raster(P, N, T, w, h, pos, nor, cover, top=True)
out.update(basin_pos=pos, basin_nor=nor, basin_cover=cover)
print("BASIN cover", round(float(cover.mean()), 3), "bounds", co.min(0).round(1), co.max(0).round(1))

w, h = 1024, 384
pos, nor, cover, piece = np.zeros((h, w, 3), "f4"), np.zeros((h, w, 3), "f4"), np.zeros((h, w), bool), np.zeros((h, w), "i2")
seen, names, profiles = {}, [], []
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != "MESH" or not any(m and m.name.startswith("Glaze1035") for m in ob.data.materials):
        continue
    P, N, T, co = tris_of(ob, "Glaze1035")
    if not len(P):
        continue
    key = tuple(np.round(np.r_[T.reshape(-1, 2).min(0), T.reshape(-1, 2).max(0)], 3))
    if key in seen:
        seen[key].append(ob.name)
        continue
    seen[key] = [ob.name]
    allv = P.reshape(-1, 3)
    c = (allv.min(0) + allv.max(0)) / 2
    rel = np.stack([np.hypot(P[..., 0] - c[0], P[..., 1] - c[1]), P[..., 2] - allv[:, 2].min(), np.full(P.shape[:2], np.ptp(allv[:, 2]))], -1)
    radial = np.stack([P[..., 0] - c[0], P[..., 1] - c[1]], -1)
    radial /= np.maximum(np.linalg.norm(radial, axis=-1, keepdims=True), 1e-6)
    nrel = np.stack([(N[..., :2] * radial).sum(-1), N[..., 2], np.zeros(P.shape[:2])], -1)      # outward-radial part, vertical part
    names.append(ob.name)
    one_p, one_n, one_c = np.zeros((h, w, 3), "f4"), np.zeros((h, w, 3), "f4"), np.zeros((h, w), bool)
    raster(rel, nrel, T, w, h, one_p, one_n, one_c)
    cnt = np.maximum(one_c.sum(1), 1)[:, None]
    profiles.append(np.concatenate([(one_p * one_c[..., None]).sum(1) / cnt, (one_n * one_c[..., None]).sum(1) / cnt, one_c.sum(1)[:, None]], 1))      # per row: r, z, H, n radial, n up, 0, texels
    raster(rel, nrel, T, w, h, pos, nor, cover, piece, len(names))
    print("GLAZE", len(names), ob.name, "uv", key, "height", round(float(np.ptp(allv[:, 2])), 2), "max radius", round(float(rel[..., 0].max()), 2), "tris", len(P))
out.update(glaze_rzh=pos, glaze_nrz=nor, glaze_cover=cover, glaze_piece=piece)
path = sys.argv[sys.argv.index("--") + 1]
np.savez_compressed(path, glaze_profiles=np.array(profiles, "f4"), glaze_names=np.array(names), glaze_shared=np.array([" || ".join(v) for v in seen.values()]), **out)
print("GLAZE cover", round(float(cover.mean()), 3))
print("RASTER DONE")
