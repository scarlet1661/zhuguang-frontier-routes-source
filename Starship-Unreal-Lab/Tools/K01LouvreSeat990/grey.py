"""Render the installed mesh and the hidden underside of the same pressing."""
from pathlib import Path
import json,sys
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io
ev=io.LAB/'Automation/Evidence'/here.name
model=ev/'model'
key='part_02488'
row=json.loads((model/'manifest.json').read_bytes())['parts'][key]
fit=json.loads((model/'fit.json').read_bytes())
raw=io.source.batch_models(model/row['fbx'],{key})[key]
faces=raw['corners'].reshape(-1,3)
pos=raw['V']*[100,-100,100]+row['pivotCm']
origin=np.array([-611,533,85])
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
new=np.arange(len(faces))>=fit['kept']
objects={}
for label,mask in [('Surround',~new),('Saddle',new)]:
    used,idx=np.unique(faces[mask],return_inverse=True)
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(((pos[used]-origin)*[.01,-.01,.01]).tolist(),[],idx.reshape(-1,3).tolist());mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(sum(mask),bool))
    mesh.normals_split_custom_set(raw['N'].reshape(-1,3,3)[mask].reshape(-1,3).tolist())
    for i,slot in enumerate(row['slots']):
        mat=bpy.data.materials.get(slot) or bpy.data.materials.new(slot);mat.use_nodes=True
        v={4:.16,7:.34,8:.51}.get(i,.40)
        bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(v,v,v,1)
        bs.inputs['Roughness'].default_value=.45;mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',raw['mat'][mask].astype(np.int32))
    obj=bpy.data.objects.new(label,mesh);scene.collection.objects.link(obj);objects[label]=obj
def aim(obj,p):obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.22,)*3
for loc,power,size in [((-2.,-4,4),330,4),((3,-2,1),200,2),((0,2,-3),220,3)]:
    light=bpy.data.lights.new('Panel','AREA');light.energy=power;light.size=size
    obj=bpy.data.objects.new('Panel',light);scene.collection.objects.link(obj);obj.location=loc;aim(obj,(0,0,0))
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Lens'));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type='ORTHO';scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=840;scene.render.resolution_y=400;scene.render.resolution_percentage=100
dest=ev/'review';dest.mkdir(exist_ok=True)
for label,eye,at,scale,isolated in [('mounted',(1.0,-4,1.45),(-.17,0,.16),4.85,False),
                                     ('detail',(1.3,-3.2,2.25),(0,0,-.30),3.3,True),
                                     ('underside',(-1.15,-2.2,-1.75),(0,0,-.38),3.55,True)]:
    objects['Surround'].hide_render=isolated
    cam.data.ortho_scale=scale;cam.location=eye;aim(cam,at)
    scene.render.filepath=str(dest/(label+'.png'));bpy.ops.render.render(write_still=True)
