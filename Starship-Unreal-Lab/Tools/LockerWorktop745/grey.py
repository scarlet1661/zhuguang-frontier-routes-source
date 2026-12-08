"""Render the exported worktop and drawer, with the real stocked C-02."""
from math import pi
import json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/LockerWorktop745'
OLD=OUT.parent/'LockerDrawer744'
spec=json.loads((OUT/'geometry.json').read_bytes())
prior=json.loads((OLD/'geometry.json').read_bytes())
assert Path(bpy.data.filepath).resolve()==Path(spec['source'])
scene=bpy.context.scene
scene.frame_set(1)
grey=bpy.data.materials.new('Neutral assembly clay')
grey.use_nodes=True
bs=grey.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.42,.43,.44,1)
bs.inputs['Roughness'].default_value=.46
glass=grey.copy()
glass.name='Neutral grey glass insert'
glass.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.14,.15,.16,1)
stock=scene.objects['C-02 - removable pump core']
pose=stock.matrix_world.copy()
stock.parent=None
stock.animation_data_clear()
stock.matrix_world=Matrix.Translation((-9.85,18.88-26.5,0))@pose
for obj in list(scene.objects):
    if obj.type in ('MESH','CURVE') and obj!=stock:
        obj.hide_render=True

def clay(obj):
    for i,slot in enumerate(obj.data.materials):
        obj.data.materials[i]=glass if slot and slot.name.split('.')[0]=='DisplayGlass' else grey

clay(stock)
for group,offset in [('ServiceWorktop',(-9.85,18.88,-3.66)),('FrontDisplayDrawer',(0,-26.5,0)),
                     ('MiddleRails',(0,-13.25,0)),('FlexLower',(0,-9.65,0)),
                     ('FlexTurn',(0,12.17-13.25,0)),('FlexUpper',(0,-6.4-26.5,0))]:
    name='SM_K01_C02_'+group
    current=name in spec['meshes']
    data=(spec if current else prior)['meshes'][name]
    bpy.ops.import_scene.fbx(filepath=str((OUT if current else OLD)/'fbx'/(name+'.fbx')),use_anim=False)
    mesh=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    width=data['bounds'][1][0]-data['bounds'][0][0]
    mesh.matrix_world=Matrix.Translation(offset)@Matrix.Rotation(pi,4,'Z')@Matrix.Scale(width/mesh.dimensions.x,4)@mesh.matrix_world
    if group=='FlexLower': mesh.scale.y*=1-13.25/(12.17+9.65)
    if group=='FlexUpper': mesh.scale.y*=1+13.25/(12.17+6.4)
    clay(mesh)

scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=950,780,100
camera=scene.camera
camera.animation_data_clear()
camera.constraints.clear()
camera.data.type='ORTHO'
(OUT/'grey').mkdir(exist_ok=True)
for name,eye,look,width,show_core in [
        ('01-open-front',(52,-91,70),(-10,5,3),102,True),
        ('02-plan-empty',(-10,6,135),(-10,6,0),128,False),
        ('03-rear',(-74,87,57),(-10,5,3),108,True)]:
    stock.hide_render=not show_core
    camera.location=eye
    camera.rotation_euler=(Vector(look)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=width
    scene.render.filepath=str(OUT/'grey'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
