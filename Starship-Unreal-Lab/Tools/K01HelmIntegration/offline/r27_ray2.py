"""Name the objects under the two vertical poles in the accepted wall frame."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

eye = Vector(room.CAMERAS["wall"][0])
rotation = (Vector(room.CAMERAS["wall"][1]) - eye).to_track_quat("-Z", "Y")
scale = math.tan(math.radians(room.CAMERAS["wall"][2]) / 2)
graph = bpy.context.evaluated_depsgraph_get()
for px, py in ((970, 250), (970, 450), (970, 700), (1190, 300), (1190, 500), (1190, 720),
               (980, 760), (1180, 760)):
    i = (px / 1920) * 96
    j = (py / 1080) * 54
    d = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
    hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, d.normalized(), distance=900)
    mat = None
    if hit and obj.type == "MESH" and face < len(obj.data.polygons):
        mat = obj.data.materials[obj.data.polygons[face].material_index].name
    print("AT", px, py, obj.name if hit else None, "|", mat,
          "|", tuple(round(c, 1) for c in point) if hit else None)
