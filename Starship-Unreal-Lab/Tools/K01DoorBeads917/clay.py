"""Isolate the normally occluded inner face and show the real closed shoe/door gap."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootBay900 import section as studio
from Exterior748.model import read_surface, source

out=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
out.mkdir(exist_ok=True)
scene,cam=studio.s,studio.cam
scene.render.resolution_x,scene.render.resolution_y=800,450
scene.cycles.samples=14
scene.cycles.device='CPU'
def surface(model,name):
    key='SM_K01_Box_'+name
    raw=source.batch_models(model/(key+'.fbx'),{key})[key]
    return np.array(read_surface(raw,100,np.zeros(3)).faces)

def smoothed(name,faces,position,mat):
    pts=studio.world(faces[:,:,:3]+position)
    coords,ix=np.unique(pts.reshape(-1,3).round(8),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(coords.tolist(),[],ix.reshape(-1,3)[:,::-1].tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    mesh.normals_split_custom_set((faces[:,::-1,3:6]*[1,-1,1]).reshape(-1,3).tolist())
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

def shot(name,center,direction,width):
    focus=Vector(studio.world(center))
    cam.location=focus+Vector(direction).normalized()*3
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    scene.render.filepath=str(out/name)
    bpy.ops.render.render(write_still=True)

door=surface(HERE/'model','DoorIn')
hinge=np.array([561.,139.9,-60.72])
leaf=smoothed('Inner door',door,hinge,studio.silver)
shot('clay-inner.png',[561,159.7,-60.72],[0.,-.43,1.],1.08)
shot('clay-oblique.png',[561,159.7,-60.72],[.48,-.73,.65],1.10)
leaf.hide_render=True
shoe=surface(HERE.parent/'K01ForeGear915/model','Shoe')[:,:,:3]+[562.,0.,-46.6]
# Trim both meshes at the same plane, looking into the cut, retaining the real 1:1 aspect.
cut_y=168.
for name,tri,mat in [('Sole',shoe,studio.sole),('Door',door[:,:,:3]+hinge,studio.silver)]:
    studio.draw(name,tri,mat,[(1,cut_y,1),(0,520,1),(0,563,-1)])
shot('clay-closed-section.png',[540.,cut_y,-59.5],[0.,1.,.008],.35)
