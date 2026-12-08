"""Three views of the exported LOD0 assemblies, including the hidden drain side."""
import json
from math import pi
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/LockerDrawer744'
spec=json.loads((OUT/'geometry.json').read_bytes())
assert Path(bpy.data.filepath).resolve()==Path(spec['source'])
scene=bpy.context.scene
scene.frame_set(1)
for obj in list(scene.objects):
    if obj.type in ('MESH','CURVE') and obj.name!='Studio bench':
        obj.hide_render=True
clay=bpy.data.materials.new('Neutral machining clay')
clay.use_nodes=True
shader=clay.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(.39,.41,.43,1)
shader.inputs['Roughness'].default_value=.48
shader.inputs['Metallic'].default_value=.15
groups={}
anchors={'DripDeck':0,'ScreenDrawer':-26.5,'MiddleRails':-13.25,
         'FlexLower':-9.65,'FlexTurn':12.17-13.25,'FlexUpper':-6.4-26.5}
for name,row in spec['meshes'].items():
    bpy.ops.import_scene.fbx(filepath=str(OUT/'fbx'/(name+'.fbx')),use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    group=name.removeprefix('SM_K01_C02_')
    span=row['bounds'][1][0]-row['bounds'][0][0]
    # FBX metre/centimetre import policy may differ between Blender versions.
    scale=span/obj.dimensions.x
    obj.matrix_world=Matrix.Translation((0,anchors[group],0)) @ Matrix.Rotation(pi,4,'Z') @ Matrix.Scale(scale,4) @ obj.matrix_world
    if group=='FlexLower': obj.scale.y*=1-13.25/(12.17+9.65)
    if group=='FlexUpper': obj.scale.y*=1+13.25/(12.17+6.4)
    for i in range(len(obj.data.materials)):
        obj.data.materials[i]=clay
    groups[group]=obj
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=840,560,100
scene.render.image_settings.file_format='PNG'
camera=scene.camera
dest=OUT/'grey'
dest.mkdir(exist_ok=True)
for name,eye,look,scale,deck_only in [
        ('01-open-front',(44,-74,56),(-9,-12,0),75,False),
        ('02-open-rear',(-56,68,46),(-9,-12,0),75,False),
        ('03-drip-deck',(44,-74,56),(-9,-12,0),75,True)]:
    for key,ob in groups.items(): ob.hide_render=deck_only and key!='DripDeck'
    camera.animation_data_clear()
    camera.constraints.clear()
    camera.location=eye
    camera.rotation_euler=(Vector(look)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'
    camera.data.ortho_scale=scale
    scene.render.filepath=str(dest/(name+'.png'))
    bpy.ops.render.render(write_still=True)
