import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
out=here.parents[1]/'Automation/Evidence'/here.name
dest=out/'review';dest.mkdir(exist_ok=True)
old=np.load(out.parent/'K01ForePlate909/plate.npz')
new=np.load(out/'plate.npz')
scene=bpy.context.scene
collection=bpy.data.collections['901 · folding fork']
for obj in list(collection.objects):bpy.data.objects.remove(obj,do_unlink=True)
for name in ('Installed shell around well','Section through far half of well','Hangar floor datum'):
    bpy.data.collections[name].hide_render=True
clay=bpy.data.materials.new('Neutral casting');clay.use_nodes=True;nodes=clay.node_tree.nodes
nodes.clear();surface=nodes.new('ShaderNodeBsdfPrincipled')
clay.node_tree.links.new(surface.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
surface.inputs['Base Color'].default_value=(.38,.38,.38,1)
surface.inputs['Roughness'].default_value=.49
all_objects={}
for name,faces in [('old',old['Shoe']),('after',new['Shoe']),('isolated',new['casting'])]:
    pts=(faces.reshape(-1,3)-[0.,180.,-12])*[.01,-.01,.01]
    pts,indices=np.unique(pts.round(7),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(pts.tolist(),[],indices.reshape(-1,3)[:,::-1].tolist())
    mesh.update();mesh.materials.append(clay)
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj);all_objects[name]=obj
cam=scene.camera;cam.data.type='ORTHO'
scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=760;scene.render.resolution_y=400;scene.render.resolution_percentage=100
def shot(filename,key,view,look,width):
    focus=Vector(look);cam.location=focus+Vector(view).normalized()*3.5
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=width
    for k,ob in all_objects.items():ob.hide_render=k!=key
    scene.render.filepath=str(dest/(filename+'.png'));bpy.ops.render.render(write_still=True)
for key in ('old','after'):
    shot(key+'-side',key,(-.09,-1.,.17),(-.01,-.13,.07),1.05)
    shot(key+'-oblique',key,(-.37,-1.,.6),(-.06,-.10,.05),1.19)
shot('isolated','isolated',(-.48,-1.,.64),(-.08,-.10,.05),1.12)
