"""Render the authored assembly from the MAIN901 studio with a single clay finish."""
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
dest=OUT/'review';dest.mkdir(exist_ok=True)
arr=np.load(OUT/'author.npz');poses=json.loads((OUT/'expected-poses.json').read_bytes())
scene=bpy.context.scene;cam=scene.camera
collection=bpy.data.collections['901 · folding fork']
for ob in list(collection.objects):bpy.data.objects.remove(ob,do_unlink=True)
for name in ('Installed shell around well','Section through far half of well','Hangar floor datum'):
    bpy.data.collections[name].hide_render=True
clay=bpy.data.materials.new('Warm grey · assembly inspection');clay.diffuse_color=(.46,.46,.44,1)
clay.use_nodes=True
nodes=clay.node_tree.nodes
nodes.clear()
shader=nodes.new('ShaderNodeBsdfPrincipled');output=nodes.new('ShaderNodeOutputMaterial')
clay.node_tree.links.new(shader.outputs[0],output.inputs['Surface'])
shader.inputs['Base Color'].default_value=(.46,.46,.44,1)
shader.inputs['Roughness'].default_value=.47
D=np.diag([1,-1,1])
def world(x):return (np.array(x)-[525,180,-95])*[.01,-.01,.01]
objects={}
for name in poses['0']:
    tri=arr[name].reshape(-1,3)*[.01,-.01,.01]
    verts,indices=np.unique(tri.round(7),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts.tolist(),[],indices.reshape(-1,3)[:,::-1].tolist());mesh.update()
    mesh.materials.append(clay);o=bpy.data.objects.new(name,mesh);collection.objects.link(o);objects[name]=o
    o.rotation_mode='QUATERNION'
    for i in range(0,201,2):
        p=poses[str(i)][name];x,z=np.array(p['forward']),np.array(p['up'])
        q=Matrix((D@np.column_stack((x,np.cross(z,x),z))@D).tolist()).to_quaternion()
        q.make_compatible(o.rotation_quaternion);o.rotation_quaternion=q
        o.location=world(p['loc']);o.keyframe_insert(data_path='rotation_quaternion',frame=i//2+1)
        o.keyframe_insert(data_path='location',frame=i//2+1)
scene.render.resolution_x=800;scene.render.resolution_y=600;scene.render.resolution_percentage=100
scene.cycles.samples=10;scene.cycles.use_denoising=True
def shot(name,fr,target,offset,width,visible):
    scene.frame_set(fr);focus=Vector(world(target))
    cam.location=focus+Vector(offset).normalized()*4;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width
    for k,o in objects.items():o.hide_render=visible is not None and k not in visible
    scene.render.filepath=str(dest/(name+'.png'));bpy.ops.render.render(write_still=True)
shot('clay-front',101,[500,183,-101],[1.,-.22,.24],1.95,None)
shot('clay-side',101,[505,180,-109],[.13,-1,.25],2.38,None)
shot('clay-sole',101,[447,179,-153],[-.76,-1,.62],1.22,{'Shoe','SlideBlock'})
shot('clay-door',101,[561,140,-78],[.64,-1,.65],1.30,{'DoorIn'})
