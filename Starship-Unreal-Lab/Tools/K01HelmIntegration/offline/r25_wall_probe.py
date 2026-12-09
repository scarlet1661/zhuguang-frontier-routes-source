"""Name the actual objects and finishes behind the starboard vent recess."""
import json
import math
from pathlib import Path
import sys
from collections import Counter

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

OUT = room.OUT.parent / "R25"
camera = room.CAMERAS["wall"]
eye = Vector(camera[0])
rotation = (Vector(camera[1]) - eye).to_track_quat("-Z", "Y")
scale = math.tan(math.radians(camera[2]) / 2)
graph = bpy.context.evaluated_depsgraph_get()
counts = Counter()
detail = {}
for j in range(54):
    for i in range(96):
        direction = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
        hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, direction.normalized(), distance=700)
        if not hit:
            continue
        material = None
        if obj.type == "MESH" and obj.data.materials:
            data = obj.data
            if face < len(data.polygons):
                material = data.materials[data.polygons[face].material_index].name
            else:
                material = "evaluated-face %d" % face
        counts[(obj.name, material)] += 1
        detail.setdefault((obj.name, material), [i, j])
room.save_json(OUT / "wall-probe.json", dict(
    camera=camera,
    hits=[dict(object=k[0], material=k[1], samples=c, pixel=detail[k]) for k, c in counts.most_common()],
    scope="First visible surface at 96x54 ray centres from the accepted wall camera."))
for (name, mat), c in counts.most_common(12):
    print(c, name, "|", mat)
# Targeted probes: the surround frame, its inner plate and one vent bore centre
# as seen in the accepted 1920 x 1080 wall frame.
def probe(px, py, label):
    i = (px / 1920) * 96 - .5
    j = (py / 1080) * 54 - .5
    direction = rotation @ Vector((((i + .5) / 48 - 1) * scale, (1 - (j + .5) / 27) * scale * 9 / 16, -1))
    hit, point, normal, face, obj, _ = bpy.context.scene.ray_cast(graph, eye, direction.normalized(), distance=700)
    material = None
    if hit and obj.type == "MESH" and obj.data.materials and face < len(obj.data.polygons):
        material = obj.data.materials[obj.data.polygons[face].material_index].name
    print("PROBE", label, px, py, obj.name if hit else None, "|", material,
          "| normal", [round(n, 2) for n in normal] if hit else None)
for px, py, label in ((600, 400, "frame upper left"), (930, 400, "frame upper right"),
                      (620, 600, "frame lower left"), (760, 430, "inner plate top"),
                      (700, 500, "vent bore left"), (820, 500, "vent bore right")):
    probe(px, py, label)
