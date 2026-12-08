from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
dest=OUT/'review';dest.mkdir(exist_ok=True)
new=np.load(OUT/'plate.npz')
old=np.load(OUT.parent/'K01ForeFoot908/author.npz')['Shoe']
casting=new['casting']
attachment=new['Shoe'][len(casting):]
start=np.flatnonzero((old==attachment[0]).all(axis=(1,2))).item()
assert np.array_equal(old[start:start+len(attachment)],attachment)
old_cast=np.concatenate([old[:start],old[start+len(attachment):]])
scene=bpy.context.scene
cam=scene.camera
col=bpy.data.collections['901 · folding fork']
for ob in list(col.objects):bpy.data.objects.remove(ob,do_unlink=True)
for name in ('Installed shell around well','Section through far half of well','Hangar floor datum'):
    bpy.data.collections[name].hide_render=True
clay=bpy.data.materials.new('Neutral cast');clay.use_nodes=True
nodes=clay.node_tree.nodes
nodes.clear()
p=nodes.new('ShaderNodeBsdfPrincipled')
out=nodes.new('ShaderNodeOutputMaterial')
clay.node_tree.links.new(p.outputs[0],out.inputs['Surface'])
p.inputs['Base Color'].default_value=(.44,.44,.42,1)
p.inputs['Roughness'].default_value=.55
objects={}
for name,tris in [('old',old_cast),('new',casting),('fittings',attachment)]:
    xyz=(tris.reshape(-1,3)-[0.,180.,-11.5])*[.01,-.01,.01]
    verts,inds=np.unique(xyz.round(7),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(),[],inds.reshape(-1,3)[:,::-1].tolist())
    mesh.update();mesh.materials.append(clay)
    obj=bpy.data.objects.new(name,mesh);col.objects.link(obj);objects[name]=obj
scene.render.resolution_x=780;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.cycles.samples=12;scene.cycles.use_denoising=True
def shot(name,offset,scale,visible):
    focus=Vector((0,-.012,.044))
    cam.location=focus+Vector(offset).normalized()*3.5
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    for k,o in objects.items():o.hide_render=k not in visible
    scene.render.filepath=str(dest/(name+'.png'));bpy.ops.render.render(write_still=True)
for key in ('old','new'):
    shot(key+'-angle',(-.48,-1.10,.40),1.23,{key,'fittings'})
    shot(key+'-top',(0.,-.001,1.),1.42,{key})
shot('new-side',(-.08,-1,.08),1.1,{'new'})
shot('new-angle-alone',(-.48,-1.10,.40),1.23,{'new'})
