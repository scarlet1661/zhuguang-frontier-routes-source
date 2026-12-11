"""Digest of every mesh object (positions, topology, UV, material names) so two files can be compared object by object.

blender <.blend> --background --python mesh_digest.py -- <out.json>
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
rows = {}
for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    me = obj.data
    h = hashlib.sha256()
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    loops = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", loops)
    sizes = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("loop_total", sizes)
    rest = hashlib.sha256()
    for part in (loops, sizes):
        rest.update(part.tobytes())
    for layer in me.uv_layers:
        uv = np.empty(len(me.loops) * 2, dtype=np.float32)
        layer.data.foreach_get("uv", uv)
        rest.update(uv.tobytes())
    sharp = np.zeros(len(me.edges), dtype=bool)
    me.edges.foreach_get("use_edge_sharp", sharp)
    rest.update(sharp.tobytes())
    rest.update(repr([m.name if m else None for m in me.materials]).encode())
    rest.update(repr([round(v, 6) for row in obj.matrix_world for v in row]).encode())
    rows[obj.name] = dict(positions=hashlib.sha256(co.tobytes()).hexdigest(), rest=rest.hexdigest(), vertices=len(me.vertices), polygons=len(me.polygons))
out.write_text(json.dumps(dict(file=Path(bpy.data.filepath).name, objects=rows), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
print("DIGEST", len(rows), "mesh objects")