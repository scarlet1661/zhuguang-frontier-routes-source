"""Offline inspection of the actual candidate with the pan partially withdrawn. No source writes."""
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[2]/'Automation/Evidence/PumpTray739'
assert Path(bpy.data.filepath).resolve() == (OUT/'C02-service-tray-B.blend').resolve()
scene = bpy.context.scene
pan = bpy.data.objects['Removable catch pan']
pan.location.y -= .14
for name in ('mat_0003', 'mat_0026', 'mat_0028'):
    mat = bpy.data.materials[name]
    mat.use_nodes = True
    node = mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = mat.diffuse_color
    node.inputs['Metallic'].default_value = mat.metallic
    node.inputs['Roughness'].default_value = mat.roughness

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.047))
ground = bpy.data.materials.new('Inspection ground')
ground.use_nodes = True
ground_shader = ground.node_tree.nodes.get('Principled BSDF')
ground_shader.inputs['Base Color'].default_value = (.038,.047,.056,1)
ground_shader.inputs['Roughness'].default_value = .84
bpy.context.object.data.materials.append(ground)
target = Vector((0, -.07, .005))
bpy.ops.object.camera_add(location=(.8, -1.38, 1.04))
camera = bpy.context.object
camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 1.05
scene.camera = camera
for loc, size, power in (((-.8,-.55,1.5), 1.35, 39), ((1.2,-.65,.7), .9, 20), ((0,1.1,.85), .8, 25)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    lamp = bpy.context.object
    lamp.rotation_euler = (target-lamp.location).to_track_quat('-Z', 'Y').to_euler()
    lamp.data.shape = 'DISK'
    lamp.data.size = size
    lamp.data.energy = power
if not scene.world:
    scene.world = bpy.data.worlds.new('Inspection world')
scene.world.use_nodes = True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (.31,.36,.42,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value = .35
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 920,570
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(OUT/'open-pan-CPU.png')
bpy.ops.render.render(write_still=True)
