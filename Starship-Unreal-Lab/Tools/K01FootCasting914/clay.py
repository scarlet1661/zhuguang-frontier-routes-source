"""Photograph the replacement on the animated MAIN913 assembly, and in isolation."""
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from foot import OUT,stance

review=OUT/'review'
review.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(stance.OUT/'balanced-gear.blend'))
scene=bpy.context.scene
scene.frame_set(1)
shoe=bpy.data.objects['after_Shoe']
old=shoe.data
data=np.load(OUT/'shoe.npz')
t=data['Shoe']
v,idx=np.unique(t.reshape(-1,3).round(5),axis=0,return_inverse=True)
new=bpy.data.meshes.new('MAIN914 tapered foot casting')
new.from_pydata((v*[.01,-.01,.01]).tolist(),[],idx.reshape(-1,3)[:,::-1].tolist())
new.update()
for m in old.materials:new.materials.append(m)
new.polygons.foreach_set('material_index',np.asarray(data['Shoe_slots'],dtype=np.int32))
cam=scene.camera
def world(p):return (np.asarray(p)-[561.,180.,-105.])*[.01,-.01,.01]
def aim(x,y,z):cam.rotation_euler=(Vector(world([x,y,z]))-cam.location).to_track_quat('-Z','Y').to_euler()
def camera(view):
    if view=='rear':
        cam.location=world([300,415,-140])
        pitch,yaw=np.radians([8.043119,-47.290610])
        direction=[math.cos(pitch)*math.cos(yaw),-math.cos(pitch)*math.sin(yaw),math.sin(pitch)]
        cam.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
        cam.data.type='PERSP';cam.data.angle=math.radians(55)
    else:
        # The near corner and the far end of the pad stay within frame on both versions.
        pos,look,scale={
            'foot':([722,353,-84],[579,180,-150],1.40),
            'bare':([489,321,-60],[579,180,-153.5],1.53),
            'plan':([579,179.99,170],[579,180,-155],1.33),
        }[view]
        cam.location=world(pos);aim(*look)
        cam.data.type='ORTHO';cam.data.ortho_scale=scale
    for o in scene.objects:
        if o.name.startswith('after_'):o.hide_render=view in ('bare','plan') and o!=shoe
        elif o.name.startswith('part_'):o.hide_render=view!='rear'
    scene.render.resolution_x,scene.render.resolution_y=(960,540) if view=='rear' else (1040,730)
    scene.render.resolution_percentage=100

def shot(view,tag):
    camera(view)
    scene.render.filepath=str(review/(view+'-'+tag+'.png'))
    bpy.ops.render.render(write_still=True)

for tag,model,views in [('before',old,('foot','bare')),('after',new,('rear','foot','bare','plan'))]:
    shoe.data=model
    for view in views:
        if tag=='after' or not (review/(view+'-'+tag+'.png')).exists():shot(view,tag)
camera('rear')
scene.render.resolution_x,scene.render.resolution_y=960,540
scene.render.filepath='//'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01-foot914.blend'))
