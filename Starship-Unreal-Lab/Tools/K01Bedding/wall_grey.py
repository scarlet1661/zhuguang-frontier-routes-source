"""Neutral studio views of the actual backrest, its mounting side and the shelf."""
from pathlib import Path
import bpy
from mathutils import Vector

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01BeddingStudy/bedside-wall-b'
bpy.ops.wm.open_mainfile(filepath=str(out/'K01-Bedside-Continuous-B.blend'))
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=20;s.cycles.use_denoising=True
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=820,454,100
s.view_settings.view_transform='AgX'
parts=[ob for ob in s.objects if ob.type=='MESH']
for o in parts:o.scale=(.01,)*3
for m in {slot.material for ob in parts for slot in ob.material_slots if slot.material}:
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    gray={'mat_0017':.35,'mat_0020':.44,'mat_0000':.10}.get(m.name,.29)
    bs.inputs['Base Color'].default_value=(gray,gray,gray,1)
    bs.inputs['Roughness'].default_value=.78 if m.name=='mat_0017' else .46
    bs.inputs['Metallic'].default_value=0 if m.name=='mat_0017' else .3
s.world=bpy.data.worlds.new('Upholstery study');s.world.use_nodes=True
sky=s.world.node_tree.nodes['Background'];sky.inputs['Color'].default_value=(.23,.25,.28,1);sky.inputs['Strength'].default_value=.68
def cm(p):return Vector((p[0]/100,-p[1]/100,p[2]/100))
center=cm((235,-299,138))
for name,offset,power,size in [('long side',(-1.35,-1.8,1.4),160,1.7),('soft rim',(1.15,1.05,1.1),130,1.4),('front fill',(1.65,-.85,.2),50,1.25)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=center+Vector(offset)
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('Study camera');cam.type='ORTHO'
c=bpy.data.objects.new('Study camera',cam);s.collection.objects.link(c);s.camera=c
folder=out/'clay';folder.mkdir(exist_ok=True)
for name,eye,target,span in [
    ('aisle-oblique',(95,-45,179),(235,-299,137),2.42),
    ('seam-and-welt',(354,-132,145),(267,-293,131),1.17),
    ('rear-mounts',(376,-558,184),(239,-306,138),2.37)]:
    c.location=cm(eye);c.rotation_euler=(cm(target)-c.location).to_track_quat('-Z','Y').to_euler();cam.ortho_scale=span
    s.render.filepath=str(folder/(name+'.png'));bpy.ops.render.render(write_still=True)
