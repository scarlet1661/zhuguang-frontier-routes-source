"""Identify the frontmost face, including equipment occlusion, in the clay study."""
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder=Path(bpy.data.filepath).parent
spec=json.loads((folder/'blockout.json').read_bytes())
added=bpy.data.objects['North wall - quarry to mouth']
base_vertices,base_faces,owners=[],[],[]
names=[]
for obj in bpy.context.scene.objects:
    if obj.type!='MESH' or obj==added:
        continue
    idx=len(base_vertices)
    base_vertices.extend(v.co[:] for v in obj.data.vertices)
    base_faces.extend(tuple(idx+j for j in p.vertices) for p in obj.data.polygons)
    owners.extend([len(names)]*len(obj.data.polygons))
    names.append(obj.name)
tree=BVHTree.FromPolygons(base_vertices,base_faces,all_triangles=True)
addition=BVHTree.FromPolygons([v.co for v in added.data.vertices],[tuple(p.vertices) for p in added.data.polygons])
step=3
results=dict(names=names,step=step,views={})
for view,c in spec['cameras'].items():
    f,r,u=np.array(c['basis'])*[1,-1,1]
    eye=Vector(np.array(c['eye'])*[1,-1,1])
    focal=640/np.tan(np.deg2rad(c['fov']/2))
    xs=np.arange(1,1280,step)
    ys=np.arange(1,720,step)
    rays=(f+(xs[None,:,None]+.5-640)*r/focal-(ys[:,None,None]+.5-360)*u/focal)
    rays/=np.linalg.norm(rays,axis=2,keepdims=True)
    who=np.full(rays.shape[:2],-1,'int16')
    which=np.full_like(who,-1)
    points=np.full(rays.shape,np.nan,dtype='float32')
    for (i,j) in np.ndindex(who.shape):
        d=Vector(rays[i,j])
        pos,_,face,d0=tree.ray_cast(eye,d)
        if face is not None:
            who[i,j]=owners[face]
            points[i,j]=[pos.x,-pos.y,pos.z]
        _,_,patch,d1=addition.ray_cast(eye,d)
        if patch is not None and (face is None or d1+.01<d0):
            which[i,j]=patch
    np.savez_compressed(folder/(view+'-hits.npz'),baseline=who,patch=which,position=points)
    front=which>=0
    totals={}
    for name in ('brow','bank','quarry'):
        counts=np.count_nonzero(np.isin(which,[i for i,r in enumerate(spec['regions']) if r==name]))
        totals[name]=int(counts)
    results['views'][view]=dict(visibleSamples=totals,samplesOverSky=int((front&(who==-1)).sum()))
(folder/'visibility.json').write_text(json.dumps(results,indent=2),'utf8')
