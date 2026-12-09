"""Recover the two r2 coating-coupon positions without re-exporting meshes."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

lab = Path(__file__).resolve().parents[3]
out = Path(sys.argv[-1]).resolve()
source = Path(bpy.data.filepath)
manifest = json.loads((source.parent / "assembly-A.json").read_bytes())
with source.open("rb") as stream:
    assert hashlib.file_digest(stream, "sha256").hexdigest() == manifest["sha256"] == "32c6b8dffb1217d0c0e346d3e9bc1adc241fce9b385bd9f0ec02681ced697d9c"
base = lab / "Automation/Evidence/K01HelmIntegration/native-r22"
rows = manifest["changes"]
modules = {r["module"] for r in rows}
names = {r["object"] for r in json.loads((base / "source-map.json").read_bytes())["objects"] if r["module"] in modules}
names.update(r["object"] for r in rows if r["action"] == "add")
names.difference_update(r["object"] for r in rows if r["action"] == "remove")
catalog = json.loads((out / "materials-source.json").read_bytes())
graph = bpy.context.evaluated_depsgraph_get()
remaining = set(catalog)
for obj in bpy.context.scene.objects:
    if obj.name not in names:
        continue
    using = {slot.material.name for slot in obj.material_slots if slot.material} & remaining
    if not using:
        continue
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
    try:
        coords = np.empty(len(mesh.vertices) * 3, "f4")
        mesh.vertices.foreach_get("co", coords)
        transform = np.array(evaluated.matrix_world, dtype=np.float32)
        center = (coords.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]).mean(axis=0).tolist()
        used = {evaluated.material_slots[i].material.name for i in {p.material_index for p in mesh.polygons}}
        for name in using & used:
            catalog[name]["representative"] = center
            remaining.remove(name)
    finally:
        evaluated.to_mesh_clear()
    if not remaining:
        break
assert not remaining, remaining
(out / "materials-source.json").write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf8")
