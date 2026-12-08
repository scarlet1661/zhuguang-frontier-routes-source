"""Keep the erected mouth wall clear of the previously excavated haul gallery."""
import json
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np

lab=Path(__file__).resolve().parents[2]
ev=lab/'Automation/Evidence'
out=ev/'Transfer622/clear'
out.mkdir(exist_ok=True,parents=True)
spec=json.loads((ev/'Rim621/fracture/blockout.json').read_bytes())
native=json.loads((ev/'RockStation613/author-p0/drift-source.json').read_bytes())
query=json.loads((ev/'RockStation613/author-p0/rock-joint/chaos.json').read_bytes())
assert len(native)==2 and native[0]['cutterVertices']==native[1]['cutterVertices'] and query['clearHalfMetreRadiusSweeps']==19
bpy.ops.wm.read_factory_settings(use_empty=True)

def solid(name,verts,faces):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def cut(subject,operand,operation):
    clone=subject.copy()
    clone.data=subject.data.copy()
    bpy.context.scene.collection.objects.link(clone)
    mod=clone.modifiers.new('Gallery clearance','BOOLEAN')
    mod.operation=operation
    mod.solver='EXACT'
    mod.object=operand
    bpy.context.view_layer.objects.active=clone
    assert bpy.ops.object.modifier_apply(modifier=mod.name)=={'FINISHED'}
    bm=bmesh.new()
    bm.from_mesh(clone.data)
    assert all(e.is_manifold for e in bm.edges)
    volume=abs(bm.calc_volume(signed=True))
    bm.free()
    return clone,volume

wall=solid('621',spec['vertices'],spec['faces'])
v=np.asarray(native[0]['cutterVertices'])/100
f=native[0]['cutterTriangles']
keep=solid('Original gallery',v.tolist(),f)
_,before=cut(wall,keep,'INTERSECT')
if before>0.001:
    # Add a small clearance at the side walls, haunches and crown. Extend
    # the approach out onto the existing apron along the gallery axis.
    centre=-78-.7*(v[:,1]-150)
    floor=-2.05+.025*(v[:,1]-139)
    v[:,0]=centre+(v[:,0]-centre)*1.018
    v[:,2]=floor+(v[:,2]-floor)*1.015-.15
    delta=np.where(v[:,1]<150,-42.,.5)
    v[:,1]+=delta
    v[:,0]-=.7*delta
    v[:,2]+=.025*delta
    cutter=solid('Approach and running clearance',v.tolist(),f)
    revised,_=cut(wall,cutter,'DIFFERENCE')
else:
    revised=wall
_,after=cut(revised,keep,'INTERSECT')
assert after<.001,(before,after)
mesh=revised.data
mesh.calc_loop_triangles()
v=np.asarray([p.co[:] for p in mesh.vertices])
f=np.asarray([p.vertices[:] for p in mesh.loop_triangles])
centre=v[f].mean(1)
spec['vertices']=v.tolist()
spec['faces']=f.tolist()
spec['regions']=['brow' if x>178 and z>72 else 'quarry' if x<-88 else 'bank' for x,y,z in centre]
spec['renderViews']=[]
(out/'blockout.json').write_text(json.dumps(spec),encoding='utf8')
record=dict(intersectionBeforeM3=before,intersectionAfterM3=after,faces=len(f),
    source='RockStation613/author-p0/drift-source.json; previously reopened 006/007 query meshes')
(out/'gallery-clearance.json').write_text(json.dumps(record,indent=2),'utf8')
print(record)
