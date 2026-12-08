"""Open the actual A3 assembly and section only the outer ship skin, keeping all seven groups."""
import json
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01ForeFootShip899'
scene=bpy.context.scene
origin=np.array([445.,180.,-163.5])
scale=np.array([.01,-.01,.01])
def world(p):return Vector((np.array(p)-origin)*scale)
def role(ob):return ob.parent and ob.parent.name.startswith('Motion /')

skin=[ob for ob in scene.objects if ob.type=='MESH' and not role(ob) and
      (ob.name.startswith('part_') or ob.name=='SM_K01_ForwardShell829')]
assert skin and any(ob.name=='part_02206' for ob in skin)
scene.frame_set(41)
trees={}
for ob in skin:
    mesh=ob.data
    mesh.calc_loop_triangles()
    vertices=[ob.matrix_world@v.co for v in mesh.vertices]
    trees[ob.name]=BVHTree.FromPolygons(vertices,[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
sole=bpy.data.objects['Original sole rubber']
v=np.array([tuple(sole.matrix_world@Vector(p)) for p in sole.bound_box])/scale+origin
center=(v.min(0)+v.max(0))/2.
def upward(x,y):
    p=world((x,y,v[:,2].min()))
    hits=[]
    for name,tree in trees.items():
        hit,_,_,length=tree.ray_cast(p,Vector((0,0,1)),3)
        if hit is not None:hits.append((length*100,name))
    return min(hits) if hits else None
probes=[]
for dx in (-33.,0.,33.):
    for dy in (-24.,0.,24.):
        hit=upward(center[0]+dx,center[1]+dy)
        if hit:probes.append(dict(x=round(center[0]+dx,2),y=round(center[1]+dy,2),aboveSoleCm=round(hit[0],2),firstSkin=hit[1]))
(OUT/'shutter-rays.json').write_text(json.dumps(dict(closed=True,soleBottomCm=round(v[:,2].min(),2),probes=probes),indent=2))
# A fixed side section at Y=188 cm retains the inboard shell, shutters and complete leg.
# Door animation moves only in Y/Z, so cut in ship space independently at every shown pose.
for ob in scene.objects:
    if ob.type=='MESH' and not role(ob) and ob not in skin:ob.hide_render=True
cam=scene.camera
cam.data.type='ORTHO';cam.data.ortho_scale=2.56
aim=world((453,178,-108))
cam.location=aim+Vector((.16,-1,.035)).normalized()*7
cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1152
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.cycles.samples=20
originals={ob:ob.data for ob in skin}
for f,label in ((1,'down'),(28,'mid'),(41,'up')):
    scene.frame_set(f)
    for ob,original in originals.items():
        m=original.copy()
        ob.data=m
        bm=bmesh.new()
        bm.from_mesh(m)
        local_plane=ob.matrix_world.inverted()@world((450,188,-100))
        normal=ob.matrix_world.to_3x3().transposed()@Vector((0,-1,0))
        bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],plane_co=local_plane,plane_no=normal,
                               clear_outer=True,dist=.000003)
        bm.to_mesh(m);bm.free()
        ob.hide_render=len(m.polygons)==0
    scene.render.filepath=str(OUT/('section-'+label+'.png'))
    bpy.ops.render.render(write_still=True)
    for ob,original in originals.items():
        copy=ob.data;ob.data=original;bpy.data.meshes.remove(copy)
