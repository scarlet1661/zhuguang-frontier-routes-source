"""R28 repair: ship the eight R26 fastener slots that were never listed, and close each drive well.

The R26 quarter-turn bodies are open collars; their slot bars existed in the scene but not in
the change list, so the native export skipped them. This round lists the existing slot objects
and adds a closed dark floor under each well. Nothing installed is edited.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room
import r27_detail as kit

SHELL = "Cabin | lining, side services and window header"
SEAL = "Cabin | compressed shadow seal"
LINERS = {"port": "R24 | port bulkhead liner with service aperture and toe draw",
          "starboard": "R24 | starboard bulkhead liner with service aperture and toe draw"}
SPOTS = (("upper inboard", 105.5, 168.5), ("upper outboard", 196.5, 168.5),
         ("lower inboard", 105.5, 93.5), ("lower outboard", 196.5, 93.5))


def build():
    if Path(bpy.data.filepath).resolve() != (room.OUT.parent / "R27/K01-R27.blend").resolve():
        raise ValueError("R28 builds on the cooked R27 scene")
    if bpy.data.collections.get("R28 | Fastener drive wells") is not None:
        raise ValueError("R28 repair already present")
    group = bpy.data.collections.new("R28 | Fastener drive wells")
    bpy.context.scene.collection.children.link(group)
    rows = []
    for side, liner_name in LINERS.items():
        liner = bpy.data.objects[liner_name]
        sign = 1 if side == "port" else -1
        for tag, y, z in SPOTS:
            body = bpy.data.objects[f"R26 | {side} bulkhead {tag} fastener"]
            slot = bpy.data.objects[f"R26 | {side} bulkhead {tag} fastener slot"]
            if slot.hide_render or not slot.visible_camera or not len(slot.data.polygons):
                raise ValueError(("Slot is not renderable", slot.name))
            hit, point, normal, _ = liner.ray_cast(Vector((470, sign * y, z)), Vector((-1, 0, 0)))
            if not hit:
                raise ValueError(("No liner face under fastener", side, tag))
            centre = liner.matrix_world @ point + Vector((0.02, 0, 0))
            middle = sum((body.matrix_world @ v.co for v in body.data.vertices), Vector()) / len(body.data.vertices)
            if (Vector((0, middle.y, middle.z)) - Vector((0, centre.y, centre.z))).length > 0.01:
                raise ValueError(("Fastener is not where R26 placed it", body.name))
            rows.append(dict(object=slot.name, module=SHELL, action="add"))
            floor = kit.Part(f"R28 | {side} bulkhead {tag} fastener well floor", SHELL)
            kit.turned(floor, centre, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)),
                       ((-0.05, 0.27), (0.03, 0.27)), 24, SEAL)
            rows.append(floor.build(group))
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
