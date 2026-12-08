"""Sample the model at standing body height. Used to size a few interior furniture blockers."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stock_parts import EVIDENCE

scene=bpy.context.scene
for ob in scene.objects:
    if ob.hide_render or not ob.visible_camera or any(c.name.startswith("Photographic stage") for c in ob.users_collection):
        ob.hide_set(True)
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
xpts=np.arange(480.,932.,2)
ypts=np.arange(-228.,230.,2)
hits=np.zeros((len(ypts),len(xpts)),dtype=np.int16)
top=np.zeros_like(hits,dtype=float)
names=[""]
lookup={}
for yi,y in enumerate(ypts):
    for xi,x in enumerate(xpts):
        hit,point,_,_,ob,_=scene.ray_cast(deps,Vector((x,-y,149.)),Vector((0,0,-1)),distance=114.)
        if not hit:continue
        if ob.name not in lookup:
            lookup[ob.name]=len(names);names.append(ob.name)
        hits[yi,xi]=lookup[ob.name]
        top[yi,xi]=point.z
np.savez_compressed(EVIDENCE/"furniture-field.npz",x=xpts,y=ypts,top=top,hits=hits,names=np.array(names))
