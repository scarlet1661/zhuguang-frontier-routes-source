"""Service-desk photograph of the actual exported geometry, for identifying the impeller and keys."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector

out=(Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else
     Path(__file__).resolve().parents[2]/'Automation/Evidence/PumpCore737')
bpy.ops.wm.open_mainfile(filepath=str(out/'C02-service.blend'))
scene=bpy.context.scene
for m in bpy.data.materials:
    color=tuple(m.diffuse_color);metal=m.metallic;rough=m.roughness
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in color[:3]],1)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=rough
core=bpy.data.objects['SM_K01_C02_Cartridge']
socket=bpy.data.objects['SM_K01_C02_Socket']
rack=bpy.data.objects['SM_K01_C02_Saddle']
core.location=(-.18,.03,.02);rack.location=(-.18,.03,0)
socket.location=(.23,.025,0)
loose=core.copy();bpy.context.collection.objects.link(loose)
axis=Vector((-.30,-.92,-.24)).normalized()
loose.rotation_euler=axis.to_track_quat('Z','Y').to_euler()
loose.location=(.048,.045,.159)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
floor=bpy.data.materials.new('Neutral service surface')
floor.diffuse_color=(.075,.083,.091,1);floor.use_nodes=True
floor.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=floor.diffuse_color
floor.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.72
bpy.context.object.data.materials.append(floor)
def light(position,power,size,tint):
    data=bpy.data.lights.new('Softbox','AREA');lamp=bpy.data.objects.new('Softbox',data)
    bpy.context.collection.objects.link(lamp);lamp.location=position
    lamp.rotation_euler=(Vector((0,0,.13))-lamp.location).to_track_quat('-Z','Y').to_euler()
    data.energy=power;data.shape='DISK';data.size=size;data.color=tint
light((-.55,.64,.92),25,.71,(.91,.95,1))
light((.35,-.48,.71),30,.53,(1,.90,.77))
light((.64,.54,.33),13,.5,(.81,.91,1))
scene.world=bpy.data.worlds.new('Neutral studio');scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.37,.40,.45,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.44
bpy.ops.object.camera_add(location=(.12,1.18,.65));cam=bpy.context.object
cam.rotation_euler=(Vector((.014,.02,.125))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=.735;cam.data.clip_start=.02
scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.view_settings.exposure=-1
scene.render.threads_mode='FIXED';scene.render.threads=4
scene.render.resolution_x=1280;scene.render.resolution_y=790;scene.render.resolution_percentage=100
scene.render.filepath=str(out/'C02-parts-detail.png')
bpy.ops.render.render(write_still=True)
