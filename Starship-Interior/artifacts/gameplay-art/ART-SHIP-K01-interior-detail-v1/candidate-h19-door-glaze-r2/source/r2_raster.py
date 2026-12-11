"""Rasterises the Coat1035 door and frame islands into UV: ship position, normal, object index; lists what stands on the doors.

blender <baseline .blend> --python r2_raster.py -- <out npz> <out json>          (read only)
Only triangles whose UVs lie inside the unit square are drawn (the door, frame and lining islands). The small H21 tabs
tile the map outside it and are listed, not drawn.
"""
import json
import sys
import bpy
import numpy as np

W = H = 1024
pos, nor, cover, piece = np.zeros((H, W, 3), "f4"), np.zeros((H, W, 3), "f4"), np.zeros((H, W), bool), np.zeros((H, W), "i2")
names, tiled, near = [], [], []
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != "MESH":
        continue
    me = ob.data
    idx = [i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] == "Coat1035"]
    co = np.array([tuple(ob.matrix_world @ v.co) for v in me.vertices]) * [1, -1, 1] if len(me.vertices) else np.zeros((0, 3))
    if not idx:
        if len(co) and co[:, 0].max() > -150 and co[:, 0].min() < 20 and co[:, 1].max() > -222 and co[:, 1].min() < -185 and co[:, 2].min() > 15 and np.ptp(co, 0).max() < 40:
            near.append(dict(object=ob.name, material=[m.name for m in me.materials if m][:2], min=co.min(0).round(2).tolist(), max=co.max(0).round(2).tolist()))
        continue
    me.calc_loop_triangles()
    rot = np.array(ob.matrix_world.to_3x3().inverted().transposed())
    uv = np.array([tuple(d.uv) for d in me.uv_layers.active.data])
    names.append(ob.name)
    drawn = 0
    for t in me.loop_triangles:
        if t.material_index not in idx:
            continue
        T = uv[list(t.loops)]
        if T.min() < -0.02 or T.max() > 1.02:
            continue
        P = co[list(t.vertices)]
        N = np.array([(rot @ np.array(nn)) * [1, -1, 1] for nn in t.split_normals])
        x, y = T[:, 0] * W - .5, T[:, 1] * H - .5
        x0, x1, y0, y1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), W - 1), max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), H - 1)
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
        if not m.any():
            continue
        yy, xx = gy[m], gx[m]
        pos[yy, xx] = a[m][:, None] * P[0] + b[m][:, None] * P[1] + c[m][:, None] * P[2]
        nor[yy, xx] = a[m][:, None] * N[0] + b[m][:, None] * N[1] + c[m][:, None] * N[2]
        cover[yy, xx] = True
        piece[yy, xx] = len(names)
        drawn += 1
    if not drawn:
        tiled.append(ob.name)
    print("COAT", len(names), ob.name, "drawn", drawn, "bounds", co.min(0).round(1), co.max(0).round(1))
rest = sys.argv[sys.argv.index("--") + 1:]
np.savez_compressed(rest[0], coat_pos=pos, coat_nor=nor, coat_cover=cover, coat_piece=piece, coat_names=np.array(names))
open(rest[1], "w", encoding="utf8").write(json.dumps(dict(drawn=[n for n in names if n not in tiled], tiledOutsideUnitSquare=tiled, standingOnDoors=near, cover=round(float(cover.mean()), 4)), ensure_ascii=False, indent=1) + "\n")
print("RASTER DONE cover", round(float(cover.mean()), 3), "near", len(near))
