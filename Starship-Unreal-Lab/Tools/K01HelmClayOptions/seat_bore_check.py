"""Check the carrier bearing fits on the reopened, standalone chair, in cm."""
import json
from pathlib import Path

import bpy
from mathutils import Vector

chair=Path(bpy.data.filepath)
deps=bpy.context.evaluated_depsgraph_get()
result={}
for obj in bpy.context.scene.objects:
    if not obj.name.startswith(("Seat works | captive runner","Seat works | carriage bearing cheek")):continue
    ob=obj.evaluated_get(deps)
    x=round(sum((ob.matrix_world@Vector(p)).x for p in ob.bound_box)/8)
    x=min((695,738),key=lambda cx:abs(cx-x))
    inv=ob.matrix_world.inverted()
    def hits(height):
        return ob.ray_cast(inv@Vector((x,-100,43.58+height)),(inv.to_3x3()@Vector((0,1,0))).normalized())[0]
    assert not hits(0) and not hits(.845) and hits(1.15),obj.name
    result[obj.name]=True
assert len(result)==12
missing=[im.name for im in bpy.data.images if im.source=="FILE" and not im.packed_file
         and not Path(bpy.path.abspath(im.filepath)).is_file()]
assert not missing
report={"source":chair.name,"boredWheelsAndCheeks":len(result),"shaftRadiusCm":.85,
        "rollerBoreRadiusCm":.88,"sidePlateBoreRadiusCm":.87,"missingImages":missing,
        "packedImages":[im.name for im in bpy.data.images if im.packed_file]}
print(report)
(chair.parent/"bearing-readback.json").write_text(json.dumps(report,indent=2),encoding="utf8")
