"""Photograph the exported shoulder and the inset petal assembly in neutral clay."""
from pathlib import Path
import json, sys
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sites import ROOT, models, src
OUT=ROOT/'Automation/Evidence/K01AftPorts924'
DEST=OUT/'review/clay'
DEST.mkdir(parents=True,exist_ok=True)
mesh,_=models()
rows=json.loads((OUT/'model/manifest.json').read_bytes())['parts']
for k,row in rows.items():
    mesh[k]=(src.batch_models(OUT/'model'/row['fbx'],{k})[k],np.array(row['pivotCm']))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y=840,480
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('studio')
scene.world.color=(.27,.27,.27)
clay=bpy.data.materials.new('Neutral modelling clay')
clay.diffuse_color=(.42,.42,.42,1)
def blender_xyz(a):
    return np.asarray(a)*[.01,-.01,.01]
items=[]
for key,(m,pivot) in mesh.items():
    v=m['V']*[100,-100,100]+pivot
    ids=m['corners'][src.triangles(m)]
    pts=v[ids]
    center=np.array([-985,-639.71,161])
    selected=(pts.max(axis=1)>=center-[330,120,170]).all(1)&(pts.min(axis=1)<=center+[330,170,200]).all(1)
    if not selected.any():continue
    materials=np.repeat(m['mat'],m['sizes']-2)
    groups=[(False,selected)] if key!='part_02478' else [(False,selected&(materials<5)),(True,selected&(materials>=5))]
    for insert,mask in groups:
        if not mask.any():continue
        vertices,local=np.unique(ids[mask].ravel(),return_inverse=True)
        geo=bpy.data.meshes.new(key)
        geo.from_pydata(blender_xyz(v[vertices]).tolist(),[],local.reshape(-1,3).tolist())
        geo.update()
        obj=bpy.data.objects.new(key,geo)
        scene.collection.objects.link(obj)
        obj.data.materials.append(clay)
        items.append((obj,insert))
focus=Vector(blender_xyz([-985,-640,161]))
for j,offset in enumerate([(-140,-170,250),(170,-80,110),(-30,110,200)]):
    light=bpy.data.lights.new('softbox','AREA')
    light.energy=[230,80,140][j]
    light.shape='DISK'
    light.size=[2.8,1.8,2.0][j]
    ob=bpy.data.objects.new('softbox',light)
    scene.collection.objects.link(ob)
    ob.location=focus+Vector(blender_xyz(offset))
    ob.rotation_euler=(focus-ob.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('camera',bpy.data.cameras.new('camera'))
scene.collection.objects.link(cam);scene.camera=cam
for name,offset,width,alone in [('side',(-30,-240,10),1.32,False),
                                ('quarter',(-142,-210,60),1.32,False),
                                ('insert',(-142,-210,60),1.32,True)]:
    for obj,insert in items:obj.hide_render=alone and not insert
    cam.location=focus+Vector(blender_xyz(offset))
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width
    scene.render.filepath=str(DEST/(name+'.png'))
    bpy.ops.render.render(write_still=True)

