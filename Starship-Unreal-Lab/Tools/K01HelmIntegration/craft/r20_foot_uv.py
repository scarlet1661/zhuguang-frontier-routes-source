"""Map actual 1080p footwell eye pixels to the two native heel-slide finish domains."""
import json
from pathlib import Path
from math import tan,radians

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[3]
ev=lab/'Automation/Evidence'
root=ev/'K01HelmClayOptions/k01-line-cockpit'
cam=json.loads((root/'day/cameras.json').read_bytes())['heels']
domains=json.loads((root/'engine/textures/footwell-surfaces.json').read_bytes())['materials']
direction=np.asarray(cam['matrix'])[:3,:3]
eye=Vector(cam['eye']);scale=tan(radians(cam['horizontalFov']/2))
graphs=bpy.context.evaluated_depsgraph_get()
out=ev/'K01HelmIntegration/craft-r20/foot-inspection';out.mkdir(exist_ok=True,parents=True)
for side in (-1,1):
    ob=bpy.data.objects[f'K01 pedals | longitudinal pressed heel slide {side}'].evaluated_get(graphs)
    mesh=ob.to_mesh();mesh.calc_loop_triangles()
    material='K01 pedals | worn heel slide '+str(side)
    tris=[tuple(t.vertices) for t in mesh.loop_triangles if ob.material_slots[t.material_index].material.name==material]
    tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],tris,all_triangles=True)
    xmin,xmax,ymin,ymax,_=next(d['domainHullCm']for d in domains if d['material']==material)
    uv=[]
    for y in range(795,1079,2):
        for x in range(120,1801,2):
            d=Vector(direction@np.array([((x+.5)/960-1)*scale,(1-(y+.5)/540)*scale*1080/1920,-1.])).normalized()
            p,n,_,_=tree.ray_cast(eye,d)
            if p is not None and n.z>.68:
                uv.append((x,y,(p.x-xmin)/(xmax-xmin),(ymax-p.y)/(ymax-ymin),n.z))
    ob.to_mesh_clear()
    print(material,len(uv))
    np.save(out/f'slide-pixel-to-uv-{side}.npy',np.asarray(uv,np.float32))
