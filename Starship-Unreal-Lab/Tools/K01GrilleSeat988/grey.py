"""Studio views of the exported surround, including the normally hidden return."""
from pathlib import Path
import json, sys
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io

out=io.LAB/'Automation/Evidence'/here.name
row=json.loads((out/'model/hatches.json').read_bytes())
fit=json.loads((out/'model/fit.json').read_bytes())
raw=io.source.batch_models(out/'model'/row['fbx'],{row['part']})[row['part']]
faces=raw['corners'].reshape(-1,3)
p=(raw['V']*[100,-100,100]+row['pivot']-[-278,222,347])*[.01,-.01,.01]
pressed=np.arange(len(faces))>=len(faces)-fit['formedTriangles']

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
for label,mask in [('Deck',~pressed),('Return',pressed)]:
    used,tris=np.unique(faces[mask],return_inverse=True)
    m=bpy.data.meshes.new(label);m.from_pydata(p[used].tolist(),[],tris.reshape(-1,3).tolist());m.update()
    m.polygons.foreach_set('use_smooth',np.ones(int(mask.sum()),bool))
    m.normals_split_custom_set(raw['N'].reshape(-1,3,3)[mask].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(label,m);scene.collection.objects.link(ob)
    for slot in raw['slots']:
        mat=bpy.data.materials.get(slot) or bpy.data.materials.new(slot);mat.use_nodes=True
        shade=.14 if slot in ('K01_Graphite','K01_VentWell') else .48
        bsdf=mat.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(shade,shade,shade,1)
        bsdf.inputs['Roughness'].default_value=.44;m.materials.append(mat)
    m.polygons.foreach_set('material_index',raw['mat'][mask].astype(np.int32))
def aim(obj):obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.20,)*3
for pos,power,size in [((-3,-4,5),550,4),((2,3,4),650,3)]:
    lamp=bpy.data.lights.new('Softbox','AREA');lamp.energy=power;lamp.size=size
    ob=bpy.data.objects.new('Softbox',lamp);scene.collection.objects.link(ob);ob.location=pos;aim(ob)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Lens'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.device='CPU';scene.cycles.use_denoising=True
scene.render.resolution_x=720;scene.render.resolution_y=420;scene.render.resolution_percentage=100
review=out/'review';review.mkdir(exist_ok=True)
for label,eye,width,hide in [('oblique',(-3.8,-4,4.7),4.9,False),('return',(1.4,-4.5,2.3),4.3,True)]:
    bpy.data.objects['Deck'].hide_render=hide;cam.location=eye;cam.data.ortho_scale=width;aim(cam)
    scene.render.filepath=str(review/('grey-'+label+'.png'));bpy.ops.render.render(write_still=True)
