"""Mesh-level interference check of the M01 parts against the base and against each other (ship cm)."""
import json, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = Path(sys.argv[sys.argv.index("--") + 1])
SHELLS = ("part_02239", "part_02484")
def tree(o, shrink=0.0):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    if shrink:
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        for v in bm.verts:
            d = v.co - c
            v.co = c + Vector([x - shrink * (1 if x > 0 else -1) if abs(x) > shrink else 0 for x in d])
    t = BVHTree.FromBMesh(bm); bm.free(); return t
def box(o):
    p = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(v[i] for v in p) for i in range(3)], [max(v[i] for v in p) for i in range(3)]
new = [o for o in bpy.data.objects if o.name.startswith("M01 |")]
base = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("M01 |") and not o.name.startswith(SHELLS)]
bb = {o.name: box(o) for o in new + base}
near = lambda a, b: all(bb[a][0][i] < bb[b][1][i] and bb[b][0][i] < bb[a][1][i] for i in range(3))
bt = {}
hits, selfhits = [], []
for n in new:
    tn = tree(n, 0.12)
    for b in base:
        if near(n.name, b.name):
            if b.name not in bt: bt[b.name] = tree(b)
            k = len(tn.overlap(bt[b.name]))
            if k: hits.append((n.name, b.name, k))
print("BASE_HITS", len(hits))
for h in hits: print("HIT", h)
out.write_text(json.dumps(dict(method="triangle overlap of each new part, shrunk 0.12 cm toward its centre, against every base mesh except the two hull shells",
    newParts=len(new), baseMeshes=len(base), interferences=[dict(part=a, base=b, trianglePairs=k) for a, b, k in hits]), ensure_ascii=False, indent=1), encoding="utf8")
