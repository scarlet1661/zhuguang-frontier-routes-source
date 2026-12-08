"""Render the actual new fixed pieces from two sides, in neutral materials."""
from pathlib import Path
import sys,json
import numpy as np
import bpy
from mathutils import Vector
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
out=here.parents[1]/'Automation/Evidence'/here.name
groups=json.loads((out/'model/groups.json').read_bytes())
k='SM_K01_Vent936Tray';r=json.loads((out/'model/manifest.json').read_bytes())['parts'][k]
m=io.read_surface(io.source.batch_models(out/'model'/r['fbx'],{k})[k],100,np.array(r['pivotCm']))
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
camera=bpy.data.cameras.new('Inspect');cam=bpy.data.objects.new('Inspect',camera);s.collection.objects.link(cam);s.camera=cam
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True
s.display.shading.show_cavity=True;s.display.shading.cavity_type='WORLD';s.display.shading.background_type='WORLD'
s.world=bpy.data.worlds.new('Slate');s.world.color=(.067,.072,.076)
s.render.resolution_x=350;s.render.resolution_y=220;s.render.resolution_percentage=100;camera.type='ORTHO'
review=out/'review';review.mkdir(exist_ok=True)
materials=[]
for name,tone in zip(r['slotAssets'],(.78,.22,.38,.63,.55,.73)):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(tone,tone,tone,1);materials.append(mat)
for label,part in groups.items():
    start=part['start'];stop=start+part['triangles'];v=np.asarray(m.faces[start:stop])[:,:,:3].reshape(-1,3)
    me=bpy.data.meshes.new(label);me.from_pydata(v.tolist(),[],np.arange(len(v)).reshape(-1,3).tolist());me.update()
    ob=bpy.data.objects.new(label,me);s.collection.objects.link(ob)
    for mat in materials:me.materials.append(mat)
    for poly,slot in zip(me.polygons,m.slots[start:stop]):poly.material_index=slot
    center=Vector((.5*(v.max(0)+v.min(0))).tolist())
    camera.ortho_scale=np.max(np.ptp(v,axis=0))*1.45
    for angle,disp in [('front',(-18,-30,26)),('reverse',(26,24,15))]:
        cam.location=center+Vector(disp);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(review/(label+'-'+angle+'.png'));bpy.ops.render.render(write_still=True)
    ob.hide_render=True

