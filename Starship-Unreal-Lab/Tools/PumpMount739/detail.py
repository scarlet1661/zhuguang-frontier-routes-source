"""CPU inspection of the actual mount, with the removable motor omitted for visibility."""
from pathlib import Path
import bpy
from mathutils import Vector


LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/PumpMount739r1'
TEXTURES=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-p0/textures'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'C2-pump-mount.blend'))
scene=bpy.context.scene
edit=bpy.data.collections['C2 editable components - cm ship origin']
edit.hide_render=False
edit.hide_viewport=False
for obj in scene.objects:
    obj.hide_render=obj.name.startswith('C2 lower motor') or obj.name not in edit.objects
mat=bpy.data.materials['MI_K0102_Pump']
mat.use_nodes=True
nodes=mat.node_tree.nodes
nodes.clear()
links=mat.node_tree.links
bs=nodes.new('ShaderNodeBsdfPrincipled')
out=nodes.new('ShaderNodeOutputMaterial')
links.new(bs.outputs[0],out.inputs['Surface'])
bc=nodes.new('ShaderNodeTexImage')
bc.image=bpy.data.images.load(str(TEXTURES/'T_K0102_Pump_BC.png'))
orm=nodes.new('ShaderNodeTexImage')
orm.image=bpy.data.images.load(str(TEXTURES/'T_K0102_Pump_ORM.png'))
orm.image.colorspace_settings.name='Non-Color'
separate=nodes.new('ShaderNodeSeparateColor')
links.new(bc.outputs[0],bs.inputs['Base Color'])
links.new(orm.outputs[0],separate.inputs[0])
links.new(separate.outputs['Green'],bs.inputs['Roughness'])
links.new(separate.outputs['Blue'],bs.inputs['Metallic'])

bench=-.25505
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,bench))
surface=bpy.data.materials.new('Inspection table')
surface.diffuse_color=(.14,.155,.16,1)
bpy.context.object.data.materials.append(surface)
target=Vector((0,-.033,-.235))
def aim(o):
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()

for xy,size,energy in [((-.25,-.44,.57),.55,30),((.5,-.22,.28),.35,13),((0,.48,.34),.5,27)]:
    bpy.ops.object.light_add(type='AREA',location=xy)
    lamp=bpy.context.object
    lamp.data.energy=energy
    lamp.data.shape='DISK'
    lamp.data.size=size
    aim(lamp)
bpy.ops.object.camera_add(location=(.28,-.76,.07))
scene.camera=bpy.context.object
scene.camera.data.type='ORTHO'
scene.camera.data.ortho_scale=.74
aim(scene.camera)
scene.world=bpy.data.worlds.new('Inspection room')
scene.world.color=(.28,.28,.28)
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=940
scene.render.resolution_y=390
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(OUT/'mount-bench-study.png')
bpy.ops.render.render(write_still=True)
