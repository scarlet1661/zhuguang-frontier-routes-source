"""Measure the angle change across the head gather on the actual blanket top."""
from pathlib import Path
import json
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

obj=bpy.data.objects['H18 | Sleep | duvet']
assert obj.matrix_world.is_identity
tree=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())
sections=[]
for y in range(192,257,2):
    pivot=196+.15*(y-213)
    heights=[]
    for offset in (-4,-2,0,2,4):
        hit,_,_,_=tree.ray_cast(Vector((pivot+offset,y,110)),Vector((0,0,-1)),45)
        if hit is None:
            raise ValueError((pivot,y))
        heights.append(hit.z)
    slopes=[math.atan2(b-a,2) for a,b in zip(heights,heights[1:])]
    sections.append(dict(y=y,x=pivot,heights=heights,
                         maxTurnDeg=max(abs(math.degrees(b-a)) for a,b in zip(slopes,slopes[1:]))))
values=sorted(s['maxTurnDeg'] for s in sections)
report=dict(sections=sections,median=values[len(values)//2],maximum=max(values))
(Path(bpy.data.filepath).parent/'duvet-profile.json').write_text(json.dumps(report,indent=1))
print('Surface turn across successive 2cm segments, median/max degrees',report['median'],report['maximum'])
