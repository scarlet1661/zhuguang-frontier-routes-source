"""Print plan extremes of finished furniture in ship coordinates to locate collision skins."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stock_parts import emit

spec={
    "Palm pad | rigid support, binding, sewn cover":(None,None),
    "Side console | formed cabin return":(None,749),
    "Console | uninterrupted top skin outside service recess":(None,None),
    "Seat rail | extruded floor track":(None,None),
    "Seat works | moulded forearm pad":(None,None)
}
data={}
for name,(start,stop) in spec.items():
    ob=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get());me=ob.to_mesh()
    try: pts=np.array([list(ob.matrix_world@v.co) for v in me.vertices])
    finally:ob.to_mesh_clear()
    pts[:,1]=abs(pts[:,1]);starts={}
    if stop:pts=pts[pts[:,0]<stop]
    for x in sorted(set(np.round(pts[:,0]/2)*2)):
        close=pts[abs(pts[:,0]-x)<=1.01]
        if not len(close):continue
        starts[str(x)]=[float(np.round(i,2)) for i in [close[:,1].min(),close[:,1].max(),close[:,2].min(),close[:,2].max()]]
    data[name]=starts
emit("furniture-sections.json",data)
