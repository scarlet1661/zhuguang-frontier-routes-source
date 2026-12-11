"""Casts rays through the baseline and names what each one meets first.

blender <baseline .blend> --python ceil_probe.py -- <out json> x,y,z,dx,dy,dz [x,y,z,dx,dy,dz ...]      (ship cm)
Retired factory parts and keep-out boxes are left out. The baseline is read, never saved.
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
rays = [list(map(float, a.split(","))) for a in args[1:]]
retire = set(json.loads(Path(bpy.data.filepath).with_name("changes.json").read_bytes())["retire"])
verts, tris, owner, names = [], [], [], []
for ob in bpy.data.objects:
    if ob.type != "MESH" or not len(ob.data.vertices) or ob.name.startswith("keep-out") or ob.name.split(" | ")[0] in retire:
        continue
    w = np.array([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices]) * [1, -1, 1]
    if w[:, 0].max() < -260 or w[:, 0].min() > 470:
        continue
    ob.data.calc_loop_triangles()
    base = len(verts)
    verts += w.tolist()
    tris += [tuple(base + i for i in t.vertices) for t in ob.data.loop_triangles]
    owner += [len(names)] * len(ob.data.loop_triangles)
    names.append(ob.name)
tree = BVHTree.FromPolygons(verts, tris, all_triangles=True)
out = []
for x, y, z, dx, dy, dz in rays:
    at, d = Vector((x, y, z)), Vector((dx, dy, dz)).normalized()
    hits = []
    for _ in range(4):
        hit = tree.ray_cast(at, d)
        if hit[0] is None:
            break
        hits.append(dict(object=names[owner[hit[2]]], at=[round(c, 3) for c in hit[0]], normal=[round(c, 2) for c in hit[1]]))
        at = hit[0] + d * 0.01
    out.append(dict(ray=[x, y, z, dx, dy, dz], hits=hits))
    print("RAY", [x, y, z], [dx, dy, dz], "->", [(h["object"][:48], h["at"]) for h in hits], flush=True)
json.dump(out, open(args[0], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
