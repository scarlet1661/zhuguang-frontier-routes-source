"""Sample along the two dark canopy rods in the pilot frame and name their objects."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

eye = Vector(room.CAMERAS["pilot"][0])
rotation = (Vector(room.CAMERAS["pilot"][1]) - eye).to_track_quat("-Z", "Y")
scale = math.tan(math.radians(room.CAMERAS["pilot"][2]) / 2)
graph = bpy.context.evaluated_depsgraph_get()
hits = {}
for start, end in (((520, 210), (880, 700)), ((1400, 210), (1040, 700))):
    for t in (i / 60 for i in range(61)):
        px = start[0] + (end[0] - start[0]) * t
        py = start[1] + (end[1] - start[1]) * t
        i = (px / 1920) * 96
        j = (py / 1080) * 54
        d = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
        hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, d.normalized(), distance=900)
        if not hit:
            continue
        mat = obj.data.materials[obj.data.polygons[face].material_index].name \
            if obj.type == "MESH" and face < len(obj.data.polygons) else None
        hits.setdefault((obj.name, mat), 0)
        hits[(obj.name, mat)] += 1
for (name, mat), n in sorted(hits.items(), key=lambda kv: -kv[1])[:14]:
    print("HIT", n, name, "|", mat)
