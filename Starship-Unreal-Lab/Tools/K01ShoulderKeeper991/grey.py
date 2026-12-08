"""Photograph the exact exported FBX, including the usually hidden clamp anchors."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io

out=io.LAB/'Automation/Evidence'/globals().get('evidence_name',here.name)
key='part_02488'
row=json.loads((out/'model/manifest.json').read_bytes())['parts'][key]
fit=json.loads((out/'model/fit.json').read_bytes())
raw=io.source.batch_models(out/'model'/row['fbx'],{key})[key]
faces=raw['corners'].reshape(-1,3)
vertices=(raw['V']*[100,-100,100]+row['pivotCm']-np.array(fit['centre']))*[.01,-.01,.01]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
parts=[]
groups=globals().get('review_groups')
if groups is None:
    groups=[('Surround',0,fit['kept']),('Shingles',fit['kept'],fit['capStart']),
            ('Service end',fit['capStart'],len(faces))]
for name,lo,hi in groups:
    ids,index=np.unique(faces[lo:hi],return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices[ids].tolist(),[],index.reshape(-1,3).tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(hi-lo,bool))
    mesh.normals_split_custom_set(raw['N'].reshape(-1,3,3)[lo:hi].reshape(-1,3).tolist())
    for i,slot in enumerate(row['slots']):
        mat=bpy.data.materials.get(slot) or bpy.data.materials.new(slot)
        mat.use_nodes=True
        value={2:.50,3:.42,4:.15,5:.54,7:.30,8:.56}.get(i,.40)
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(value,value,value,1)
        bs.inputs['Roughness'].default_value=.42
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',raw['mat'][lo:hi].astype(np.int32))
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    parts.append(obj)


def aim(obj,at):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()


scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.20,)*3
for loc,power,size in [((-2,-4,4),480,4),((3,-3,1),240,3),((0,2,2),360,3)]:
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=power
    light.size=size
    obj=bpy.data.objects.new('Softbox',light)
    scene.collection.objects.link(obj)
    obj.location=loc
    aim(obj,(0,0,0))
camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Lens'))
scene.collection.objects.link(camera)
scene.camera=camera
camera.data.type='ORTHO'
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=800
scene.render.resolution_y=480
scene.render.resolution_percentage=100
dest=out/'review'
dest.mkdir(exist_ok=True)
for name,eye,look,scale,cap_only in globals().get('review_views',[
        ('grey-mounted',(2.8,-5.2,1.7),(1.12,.45,.25),5.0,False),
        ('grey-oblique',(-1.2,-4,1.1),(.60,.24,.25),3.55,False),
        ('grey-keeper',(-1.3,-2.2,.95),(0,0,-.01),1.62,True)]):
    parts[0].hide_render=parts[1].hide_render=cap_only
    camera.location=eye
    aim(camera,look)
    camera.data.ortho_scale=scale
    scene.render.filepath=str(dest/(name+'.png'))
    bpy.ops.render.render(write_still=True)
