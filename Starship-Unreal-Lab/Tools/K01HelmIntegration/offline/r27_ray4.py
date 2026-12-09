"""Identify the thin black frame rods crossing the windscreen in the pilot frame."""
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
for px, py in ((700, 430), (690, 400), (1220, 430), (1235, 400), (560, 210), (1370, 200)):
    i = (px / 1920) * 96
    j = (py / 1080) * 54
    d = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
    hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, d.normalized(), distance=900)
    mat = None
    if hit and obj.type == "MESH" and face < len(obj.data.polygons):
        mat = obj.data.materials[obj.data.polygons[face].material_index].name
    print("AT", px, py, obj.name if hit else None, "|", mat,
          "|", tuple(round(c, 1) for c in point) if hit else None)
