"""Name the surface seen at the dark right-hand door leaf in the rear camera."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

eye = Vector(room.CAMERAS["rear"][0])
rotation = (Vector(room.CAMERAS["rear"][1]) - eye).to_track_quat("-Z", "Y")
scale = math.tan(math.radians(room.CAMERAS["rear"][2]) / 2)
graph = bpy.context.evaluated_depsgraph_get()
for px, py, label in ((1420, 860, "right leaf centre"), (1350, 700, "right leaf upper"),
                      (1180, 880, "left leaf centre"), (900, 700, "left leaf upper")):
    i = (px / 1920) * 96
    j = (py / 1080) * 54
    direction = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
    hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, direction.normalized(), distance=900)
    material = None
    if hit and obj.type == "MESH" and obj.data.materials and face < len(obj.data.polygons):
        material = obj.data.materials[obj.data.polygons[face].material_index].name
    print("PROBE", label, px, py, obj.name if hit else None, "|", material)
