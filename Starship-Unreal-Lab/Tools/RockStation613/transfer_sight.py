"""Map the visible cut and its occluders onto an existing berth photograph."""
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


source = Path(bpy.data.filepath).parent
evidence = source.parents[1]
out = evidence/'Transfer622'
out.mkdir(exist_ok=True)
view = json.loads((source/'blockout.json').read_bytes())['cameras']['berth-wide']
flip = np.array([1,-1,1])
forward,right,up = np.asarray(view['basis'])*flip
eye = Vector(np.asarray(view['eye'])*flip)
focal = 640/np.tan(np.deg2rad(view['fov']/2))
objs = [o for o in bpy.context.scene.objects if o.type=='MESH']
names = [o.name for o in objs]
vertices,faces,owners = [],[],[]
for obj in objs:
    start=len(vertices)
    vertices.extend(v.co[:] for v in obj.data.vertices)
    faces.extend(tuple(start+i for i in f.vertices) for f in obj.data.polygons)
    owners.extend([names.index(obj.name)]*len(obj.data.polygons))
whole = BVHTree.FromPolygons(vertices, faces)
cut_mesh=bpy.data.objects['004'].data
cut=BVHTree.FromPolygons([v.co[:] for v in cut_mesh.vertices],[tuple(f.vertices) for f in cut_mesh.polygons])
shape=(90,320)
owner=np.full(shape,-1,np.int16)
has_cut=np.zeros(shape,bool)
position=np.zeros((*shape,3),np.float32)
normal=np.zeros_like(position)
for i,j in np.ndindex(shape):
    y,x=4*i+2,4*j+2
    ray=Vector(forward+(x+.5-640)*right/focal-(y+.5-360)*up/focal).normalized()
    has_cut[i,j]=cut.ray_cast(eye,ray)[2] is not None
    point,n,face,_=whole.ray_cast(eye,ray)
    if face is not None:
        owner[i,j]=owners[face]
        position[i,j]=np.array(point)*flip
        normal[i,j]=np.array(n)*flip

def light_samples(mount,aim,radius,outer_angle):
    # Direct-light reach is a geometry test. It excludes bounce light and
    # the actual color response of the Shipping material.
    mount=np.array(mount)
    axis=np.asarray(aim)-mount
    axis=axis/np.linalg.norm(axis)
    point_to_lamp=mount-position
    distance=np.linalg.norm(point_to_lamp,axis=-1)
    unit=point_to_lamp/np.maximum(distance[:,:,None],.001)
    in_cone=(-unit@axis>np.cos(np.deg2rad(outer_angle))) & (distance<radius) & (owner>=0)
    # Cast from the surface towards the emitter, never from inside a fixture.
    clear=np.zeros(shape,bool)
    for i,j in zip(*np.where(in_cone)):
        direct=Vector(unit[i,j]*flip)
        start=Vector(position[i,j]*flip)+direct*.015
        clear[i,j]=whole.ray_cast(start,direct,max(0.,float(distance[i,j])-.04))[2] is None
    return in_cone,clear

def fixture_on_west_column():
    # Fix the emitter to the outer west wall of the installed load-bearing
    # gantry. Trace from free space so the point is on an actual steel face.
    geom=bpy.data.objects['000'].data
    tree=BVHTree.FromPolygons([v.co[:] for v in geom.vertices],[tuple(f.vertices) for f in geom.polygons])
    p,n,face,_=tree.ray_cast(Vector((-58,-75,31)),Vector((1,0,0)))
    assert face is not None and p.x < -40 and abs(n.x) > .9
    mount=np.asarray(p)*flip
    # The exterior is on the side of the ray origin, independently of
    # reflected FBX winding. The first hit is the west face of the flange.
    exterior=n if n.x<0 else -n
    emitter=mount+np.asarray(exterior)*flip*.40
    return mount,emitter


cpp=(evidence.parents[1]/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp').read_text('utf-8-sig')
assert 'ServiceLamp({3000,7300,3345},{-800,10800,1400},7500,8200,17,35' in cpp
in_cone,clear=light_samples([30,73,33.45],[-8,108,14],82,35)
mount,emitter=fixture_on_west_column()
aim=[-61,129,7]
side_cone,side_clear=light_samples(emitter,aim,95,32)
distance=np.linalg.norm(emitter-position,axis=-1)
unit=(emitter-position)/np.maximum(distance[:,:,None],.001)
# Geometry may contain reflected winding. Choose the face which looks at
# the camera; only the player-visible side can receive direct illumination.
to_eye=(np.asarray(eye)*flip)-position
outward=np.where(((to_eye*normal).sum(2)<0)[:,:,None],-normal,normal)
cosine=np.maximum(0.,(outward*unit).sum(2))
direction=np.asarray(aim)-emitter
axis=direction/np.linalg.norm(direction)
cos_outer,cos_inner=np.cos(np.deg2rad([32,19]))
angular=np.clip((-unit@axis-cos_outer)/(cos_inner-cos_outer),0,1)**2
attenuation=np.maximum(0.,1-(distance/95)**4)**2
lux=7500*cosine*angular*attenuation/np.maximum(distance**2,.001)
lux[~side_clear]=0
np.savez_compressed(out/'berth-rays.npz',names=np.array(names),owner=owner,hasCut=has_cut,position=position,
    normal=normal,inCone=in_cone,unshadowed=clear,sideCone=side_cone,sideClear=side_clear,estimatedLux=lux)
(out/'mount.json').write_text(json.dumps(dict(
    studyOnly=True,installed=False,mountMesh='belt_mine/000',stationMetres=mount.tolist(),
    emitter=emitter.tolist(),aim=aim,cd=7500,radiusM=95,innerDegrees=19,outerDegrees=32,
    note='Direct illuminance estimate at the sampled camera-facing triangles. Exposure and material response are excluded.'
),indent=2),'utf8')
