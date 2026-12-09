"""Survey what a seated or standing player actually sees and how finely it is modelled.

For each review camera a ray grid records which object fills each sample. Objects are
ranked by seen share x coarseness (visible samples per triangle), so large flat factory
sheets in plain sight come first and dense fittings come last.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

VIEWS = ["whole", "rear", "wall", "overhead", "windscreen", "feet", "pilot", "port", "seat-deck",
         "console-starboard", "console-port"]
graph = bpy.context.evaluated_depsgraph_get()
room.preview.select_visor(False)
tris = {}
table = {}
for view in VIEWS:
    eye = Vector(room.CAMERAS[view][0])
    rotation = (Vector(room.CAMERAS[view][1]) - eye).to_track_quat("-Z", "Y")
    scale = math.tan(math.radians(room.CAMERAS[view][2]) / 2)
    for i in range(128):
        for j in range(72):
            d = rotation @ Vector((((i + .5) / 64 - 1) * scale, (1 - (j + .5) / 36) * scale * 9 / 16, -1))
            hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, d.normalized(),
                                                                         distance=700)
            if not hit or obj.type != "MESH":
                continue
            if obj.name not in tris:
                obj.data.calc_loop_triangles()
                tris[obj.name] = max(1, len(obj.data.loop_triangles))
            row = table.setdefault(obj.name, {"samples": 0, "views": {}, "faces": set(), "near": 1e9})
            row["samples"] += 1
            row["views"][view] = row["views"].get(view, 0) + 1
            row["faces"].add(face)
            row["near"] = min(row["near"], (point - eye).length)
rows = []
for name, row in table.items():
    seen_faces = len(row["faces"])
    rows.append(dict(object=name, samples=row["samples"], triangles=tris[name], seenFaces=seen_faces,
                     samplesPerSeenFace=round(row["samples"] / seen_faces, 1),
                     nearestCm=round(row["near"], 1),
                     views=dict(sorted(row["views"].items(), key=lambda kv: -kv[1])[:4])))
rows.sort(key=lambda r: -r["samples"] * r["samplesPerSeenFace"])
out = Path(bpy.data.filepath).parent / "survey.json"
out.write_text(json.dumps(dict(source=room.preview.digest(Path(bpy.data.filepath)), views=VIEWS,
                               grid=[128, 72], rows=rows), ensure_ascii=False, indent=1),
               encoding="utf8")
for r in rows[:40]:
    print("SEEN", r["samples"], "perFace", r["samplesPerSeenFace"], "tris", r["triangles"],
          "near", r["nearestCm"], r["object"], r["views"])
