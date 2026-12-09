"""Ray-probe the wall bay from the accepted wall camera to name each visible part."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

eye = Vector(room.CAMERAS["wall"][0])
aim = Vector(room.CAMERAS["wall"][1])
fov = room.CAMERAS["wall"][2]
rotation = (aim - eye).to_track_quat("-Z", "Y")
scale = math.tan(math.radians(fov) / 2)
graph = bpy.context.evaluated_depsgraph_get()
seen = {}
grid = [(x, y) for x in range(300, 1400, 55) for y in range(240, 900, 55)]
for px, py in grid:
    i = (px / 1920) * 96
    j = (py / 1080) * 54
    d = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
    hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, d.normalized(), distance=900)
    if not hit:
        continue
    mat = None
    if obj.type == "MESH" and obj.data.materials and face < len(obj.data.polygons):
        mat = obj.data.materials[obj.data.polygons[face].material_index].name
    key = (obj.name, mat)
    seen.setdefault(key, []).append((round(point.x, 1), round(point.y, 1), round(point.z, 1)))
for (name, mat), pts in sorted(seen.items(), key=lambda kv: -len(kv[1])):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    print("HIT", len(pts), name, "|", mat, "|", (round(min(xs), 1), round(max(xs), 1)),
          (round(min(ys), 1), round(max(ys), 1)), (round(min(zs), 1), round(max(zs), 1)))
