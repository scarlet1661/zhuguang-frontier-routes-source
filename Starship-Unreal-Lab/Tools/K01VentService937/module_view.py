"""Two grey inspection views from the delivered cartridge FBX, including its concealed face."""
import sys,json
from pathlib import Path
import numpy as np,bpy
from mathutils import Vector
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
d=here.parents[1]/'Automation/Evidence'/here.name
parts=json.loads((d/'model/manifest.json').read_bytes())['parts']; name='SM_K01_Vent937Cartridge';r=parts[name]
src=io.source.batch_models(d/'model'/r['fbx'],{name})[name]
surface=io.read_surface(src,100,np.zeros(3));tri=np.array(surface.faces)[:,:,:3]
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
m=bpy.data.meshes.new('Drive control');verts=tri.reshape(-1,3)
m.from_pydata(verts.tolist(),[],np.arange(len(verts)).reshape(-1,3).tolist());m.update()
ob=bpy.data.objects.new('Module',m);s.collection.objects.link(ob)
for name,tone in zip(r['slotAssets'],(.81,.25,.40,.65,.52,.72)):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(tone,tone,tone,1);m.materials.append(mat)
for poly,slot in zip(m.polygons,surface.slots):poly.material_index=slot
camdata=bpy.data.cameras.new('Inspect');cam=bpy.data.objects.new('Inspect',camdata);s.collection.objects.link(cam);s.camera=cam
camdata.type='ORTHO';camdata.ortho_scale=23.5;s.render.engine='BLENDER_WORKBENCH'
s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_cavity=True;s.display.shading.cavity_type='WORLD';s.display.shading.show_shadows=True
s.display.shading.background_type='WORLD';s.world=bpy.data.worlds.new('Grey');s.world.color=(.047,.051,.054)
s.render.resolution_x=510;s.render.resolution_y=330;s.render.resolution_percentage=100
destination=d/'review';destination.mkdir(exist_ok=True)
target=Vector((0,-.55,4.1))
for name,delta in [('grip',(18,-32,22)),('plugs',(18,-32,-25))]:
    cam.location=target+Vector(delta);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(destination/('grey-'+name+'.png'));bpy.ops.render.render(write_still=True)

