"""Same-camera CPU studio views of the two removable frame skins."""
from pathlib import Path
import bpy
from mathutils import Vector

evidence = Path(__file__).resolve().parents[2]/'Automation/Evidence'
for variant in ('A','B'):
    dest = evidence/('ServiceEntryFinish'+variant)
    bpy.ops.wm.open_mainfile(filepath=str(dest/'K01_ServiceEntryContinuous.blend'))
    shell = bpy.data.objects['Continuous folded door surround']
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj != shell
    for mat in shell.data.materials:
        rgba = tuple(mat.diffuse_color)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = rgba
        bsdf.inputs['Roughness'].default_value = .42
        bsdf.inputs['Metallic'].default_value = .45
    def aim(obj, point):
        obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=12
    scene.render.threads_mode='FIXED'
    scene.render.threads=4
    scene.render.resolution_x,scene.render.resolution_y=800,560
    scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Studio ambient')
    scene.world.color=(.12,.13,.14)
    for loc,energy,size in [((3,-2,4),380,2.5),((1,4,2),160,2)]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        light=bpy.context.object
        light.data.energy,light.data.shape,light.data.size=energy,'DISK',size
        aim(light,(.13,.95,.75))
    bpy.ops.object.camera_add(location=(4,-.5,1.75))
    cam=bpy.context.object
    scene.camera=cam
    cam.data.type='ORTHO'
    cam.data.ortho_scale=2.50
    aim(cam,(.13,.95,1.02))
    scene.render.filepath=str(dest/'cpu-upper-frame.png')
    bpy.ops.render.render(write_still=True)
