"""Name the ceiling panels actually visible from the overhead camera, with their polygon counts."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

eye = Vector(room.CAMERAS["overhead"][0])
rotation = (Vector(room.CAMERAS["overhead"][1]) - eye).to_track_quat("-Z", "Y")
scale = math.tan(math.radians(room.CAMERAS["overhead"][2]) / 2)
graph = bpy.context.evaluated_depsgraph_get()
seen = {}
for px in range(200, 1800, 60):
    for py in range(120, 980, 60):
        i = (px / 1920) * 96
        j = (py / 1080) * 54
        d = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
        hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, d.normalized(), distance=900)
        if hit:
            seen[obj.name] = seen.get(obj.name, 0) + 1
for name, count in sorted(seen.items(), key=lambda kv: -kv[1])[:15]:
    o = bpy.data.objects[name]
    print("ROOF", count, name, "polys", len(o.data.polygons),
          [m.name for m in o.data.materials if m][:3])
