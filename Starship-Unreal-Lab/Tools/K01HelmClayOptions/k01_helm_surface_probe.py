"""Identify visible surfaces for the same pilot frame, rather than guessing from colour."""
import bpy
from mathutils import Vector
from pathlib import Path
import json
import sys
camera=bpy.data.objects['Pilot | original eye looking down']
scene=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
fr=camera.data.view_frame(scene=scene)
xmin,xmax=min(v.x for v in fr),max(v.x for v in fr)
ymin,ymax=min(v.y for v in fr),max(v.y for v in fr)
def hit(x,y):
    ori=camera.matrix_world.translation.copy()
    vec=(camera.matrix_world.to_3x3()@Vector((xmin+x*(xmax-xmin),ymax-y*(ymax-ymin),fr[0].z))).normalized()
    for _ in range(40):
        ok,p,_,i,o,_=scene.ray_cast(dg,ori,vec)
        if not ok:return None
        if not o.hide_render and i>=0:
            eo=o.evaluated_get(dg);materials=eo.material_slots
            ma=materials[eo.data.polygons[i].material_index].name if materials else ""
            return [o.name,ma,[round(v,2) for v in p]]
        ori=p+vec*.012
    return None
report={str((x,y)):hit(x,y) for x,y in ((.25,.155),(.50,.155),(.5,.21),(.17,.225),(.3,.22),(.76,.26),(.72,.30),(.10,.30),(.5,.69),(.61,.73))}
print(json.dumps(report,ensure_ascii=True))
