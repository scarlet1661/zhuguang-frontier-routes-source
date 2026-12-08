"""Four views of the exported LOD0 geometry in one neutral clay material."""
from pathlib import Path
import bpy
from mathutils import Vector

OUT=Path(__file__).resolve().parents[2]/'Automation/Evidence/LockerShelf743/r1'
views=OUT/'views'
views.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(OUT/'LockerServiceTop-B.blend'))
scene=bpy.context.scene
ob=next(o for o in scene.objects if o.type=='MESH')
clay=bpy.data.materials.new('Machined neutral clay')
clay.diffuse_color=(.48,.49,.50,1)
clay.use_nodes=True
bs=clay.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value=(.42,.45,.47,1)
bs.inputs['Roughness'].default_value=.35
bs.inputs['Metallic'].default_value=.23
for slot in ob.material_slots:
    slot.material=clay

world=bpy.data.worlds.new('Studio')
scene.world=world
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.41,.45,.50,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.40
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=18
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=4
scene.render.resolution_x=760
scene.render.resolution_y=500
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'

def light(name,pos,power,size):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power
    data.shape='DISK'
    data.size=size
    item=bpy.data.objects.new(name,data)
    scene.collection.objects.link(item)
    item.location=pos
    item.rotation_euler=(-item.location).to_track_quat('-Z','Y').to_euler()

light('Window',(-.45,.12,.86),32,.48)
light('Fill',(.68,.57,.55),12,.65)
light('Rear edge',(.28,-.75,.36),22,.44)
camera=bpy.data.cameras.new('Inspection')
camera.type='ORTHO'
cam=bpy.data.objects.new('Inspection camera',camera)
scene.collection.objects.link(cam)
scene.camera=cam
# Board coordinates for eye & target are ship cm; convert here exactly as for the mesh.
for name,eye,target,scale in [
    ('clay-oblique',(54,-86,60),(0,0,0),.82),('clay-top',(0,-.001,125),(0,0,0),1.03),
    ('clay-pry',(17,-68,20),(0,-25,4.5),.365),
    ('clay-fastener',(-30,-51,30),(-15.0,-23.8,5.7),.15)]:
    def conv(p):
        return Vector((p[0]/100,-p[1]/100,p[2]/100))
    cam.location=conv(eye)
    cam.rotation_euler=(conv(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    camera.ortho_scale=scale
    scene.render.filepath=str(views/(name+'.png'))
    bpy.ops.render.render(write_still=True)
