from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01RoofWalk989.model import read,out,body,hull

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
target=np.array([172,-288,322.])
for folder,row,label,shade in [(hull,body,'Roof',.55),(out,json.loads((out/'station.json').read_bytes()),'Walk',.32)]:
    raw,p=read(folder,row)
    faces=raw['corners'].reshape(-1,3)
    q=p[faces]
    lower,upper=np.array([-225,-411,275]),np.array([449,-145,405])
    keep=((q.max(1)>=lower)&(q.min(1)<=upper)).all(axis=1)
    used,ids=np.unique(faces[keep],return_inverse=True)
    m=bpy.data.meshes.new(label)
    m.from_pydata(((p[used]-target)*[.01,-.01,.01]).tolist(),[],ids.reshape(-1,3).tolist());m.update()
    m.polygons.foreach_set('use_smooth',np.ones(int(keep.sum()),bool))
    m.normals_split_custom_set(raw['N'].reshape(-1,3,3)[keep].reshape(-1,3).tolist())
    obj=bpy.data.objects.new(label,m);scene.collection.objects.link(obj)
    mat=bpy.data.materials.new(label);mat.diffuse_color=(shade,shade,shade,1);m.materials.append(mat)
def aim(obj):obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.3,)*3
for pos,power,size in [((-2,-4,6),380,4),((3,4,4),500,3)]:
    l=bpy.data.lights.new('Area','AREA');l.energy=power;l.size=size
    obj=bpy.data.objects.new('Area',l);scene.collection.objects.link(obj);obj.location=pos;aim(obj)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=3.95
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.resolution_x=740;scene.render.resolution_y=360;scene.render.resolution_percentage=100
dest=out.parent/'review';dest.mkdir(exist_ok=True)
for label,eye,hide in [('grey-oblique',(-2,-4,2.5),False),('grey-return',(2.2,-4.3,-1.4),True)]:
    bpy.data.objects['Roof'].hide_render=hide
    cam.location=eye;aim(cam);scene.render.filepath=str(dest/(label+'.png'))
    bpy.ops.render.render(write_still=True)
