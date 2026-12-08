"""Studio views of the checked upper carrier with and without its adjacent bodies."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ForePlate909 import plate
out=plate.OUT.parent/here.name
dest=out/'review'
dest.mkdir(exist_ok=True)
groups=np.load(plate.prior.OUT/'author.npz')
new=np.load(out/'carrier.npz')['Carrier']
pose=plate.motion(1.)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=550,440,100
scene.world=bpy.data.worlds.new('Backdrop')
scene.world.color=(.23,.23,.23)
origin=np.array([530.,192.,-66.])
objs={}
for name in ['Carrier','Mount','Box','RearCarrier','Fork']:
    tri=new if name=='Carrier' else groups[name]
    rot,loc=pose[name]
    pts=((tri.reshape(-1,3)@rot.T+loc-origin)*[.01,-.01,.01])
    pts,ix=np.unique(pts.round(7),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pts.tolist(),[],ix.reshape(-1,3)[:,::-1].tolist())
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(ob)
    objs[name]=ob
def point(ob,look):
    ob.rotation_euler=(Vector(look)-ob.location).to_track_quat('-Z','Y').to_euler()
for pos,w,size in [((1.5,-1.,2.),145,1.8),((1.,2.,.2),90,1.4),((-1.,0.,1.),100,1.)]:
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=w
    light.shape='DISK';light.size=size
    ob=bpy.data.objects.new('Softbox',light);scene.collection.objects.link(ob)
    ob.location=pos;point(ob,(0,0,0))
camera=bpy.data.cameras.new('Camera');camera.type='ORTHO'
cam=bpy.data.objects.new('Camera',camera);scene.collection.objects.link(cam);scene.camera=cam
for name,vec,alone in [('front',(1.,.04,-.27),False),('three-quarter',(1.,-.80,-.27),False),('carrier-alone',(1.,-.80,-.27),True)]:
    camera.ortho_scale=.90
    cam.location=Vector(vec).normalized()*3.
    point(cam,(0,0,0))
    for key,ob in objs.items():
        ob.hide_render=alone and key!='Carrier'
    scene.render.filepath=str(dest/('clay-'+name+'.png'))
    bpy.ops.render.render(write_still=True)

