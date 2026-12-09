"""Compare one remapped object between the R24 and R25 saves, attribute by attribute."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

NAME = "R24 windscreen | crown rail 1"


def parts(obj, graph):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        out = {}
        co = np.empty(len(mesh.vertices) * 3, dtype="f8")
        mesh.vertices.foreach_get("co", co)
        out["positions"] = hashlib.sha256(np.round(co.reshape(-1, 3), 5).tobytes()).hexdigest()
        nor = np.empty(len(mesh.corner_normals) * 3, dtype="f8")
        mesh.corner_normals.foreach_get("vector", nor)
        out["normals"] = hashlib.sha256(np.round(nor.reshape(-1, 3), 4).tobytes()).hexdigest()
        if len(mesh.uv_layers):
            uv = np.empty(len(mesh.loops) * 2, dtype="f8")
            mesh.uv_layers[0].data.foreach_get("uv", uv)
            out["uv"] = hashlib.sha256(np.round(uv.reshape(-1, 2), 5).tobytes()).hexdigest()
        else:
            out["uv"] = "none"
        idx = np.empty(len(mesh.loop_triangles) * 3, dtype="i8")
        mesh.loop_triangles.foreach_get("vertices", idx)
        out["indices"] = hashlib.sha256(idx.tobytes()).hexdigest()
        out["vertices"] = len(mesh.vertices)
        out["triangles"] = len(mesh.loop_triangles)
        out["smoothFaces"] = sum(1 for p in mesh.polygons if p.use_smooth)
        out["sharpEdges"] = sum(1 for e in mesh.edges if e.use_edge_sharp)
        out["materials"] = [m.name for m in mesh.materials]
        return out
    finally:
        ev.to_mesh_clear()


obj = bpy.data.objects[NAME]
tag = "r24" if "R24" in str(Path(bpy.data.filepath).parent.name) else "r25"
out = Path(bpy.data.filepath).parent.parent / "R25" / f"attr-{tag}.json"
out.parent.mkdir(parents=True, exist_ok=True)
room.save_json(out, parts(obj, bpy.context.evaluated_depsgraph_get()))
print(out)
