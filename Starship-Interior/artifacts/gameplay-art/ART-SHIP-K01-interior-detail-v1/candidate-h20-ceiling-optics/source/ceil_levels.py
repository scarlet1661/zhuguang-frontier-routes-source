"""Prints the distinct ship-cm coordinate levels of named baseline meshes, and what lies inside a probe box.

blender <baseline .blend> --python ceil_levels.py -- <out json> name-part;name-part;... [x0,y0,z0,x1,y1,z1 ...]
"""
import json
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
out, parts = args[0], [p for p in args[1].split(";") if p]
boxes = [list(map(float, a.split(","))) for a in args[2:]]


def world(ob):
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    m = np.array(ob.matrix_world)
    w = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    w[:, 1] *= -1
    return w


def levels(values, tol=0.005):
    values = np.sort(values)
    keep = [values[0]]
    for v in values[1:]:
        if v - keep[-1] > tol:
            keep.append(v)
    return [round(float(v), 3) for v in keep]


result = dict(objects={}, boxes=[])
meshes = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices)]
for ob in meshes:
    if not any(p in ob.name for p in parts):
        continue
    w = world(ob)
    row = dict(verts=len(w), mats=[s.material.name if s.material else None for s in ob.material_slots])
    for i, axis in enumerate("xyz"):
        lv = levels(w[:, i])
        row[axis] = lv if len(lv) <= 40 else lv[:8] + ["..."] + lv[-8:] + [len(lv)]
    centre = (w.min(0) + w.max(0)) / 2
    for axis, (a, b) in dict(z=(0, 1), x=(1, 2), y=(0, 2)).items():
        r = np.hypot(w[:, a] - centre[a], w[:, b] - centre[b])
        lv = levels(r, 0.01)
        if len(lv) <= 14:
            k = "xyz".index(axis)
            row["radii about " + axis] = [(rr, levels(w[np.abs(r - rr) < 0.011, k])) for rr in lv]
    result["objects"][ob.name] = row
for box in boxes:
    lo, hi = np.array(box[:3]), np.array(box[3:])
    hits = []
    for ob in meshes:
        if ob.name.startswith("keep-out"):
            continue
        w = world(ob)
        if (w.max(0) < lo).any() or (w.min(0) > hi).any():
            continue
        inside = ((w >= lo) & (w <= hi)).all(1)
        hits.append(dict(name=ob.name, lo=np.round(w.min(0), 2).tolist(), hi=np.round(w.max(0), 2).tolist(), inside=int(inside.sum()),
                         state=ob.get("ship_client_state", ""), mats=[s.material.name if s.material else None for s in ob.material_slots]))
    result["boxes"].append(dict(box=box, hits=hits))
json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("LEVELS", len(result["objects"]))
