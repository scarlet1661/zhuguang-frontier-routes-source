"""Three neutral views of the editable B geometry at its untouched ship coordinates."""
from pathlib import Path

import bpy
from mathutils import Vector

OUT=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/turned-back-b"
bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-Bunk-TurnedBack-B.blend"))
s=bpy.context.scene
s.render.engine="CYCLES"
s.cycles.device="CPU"
s.cycles.samples=16
s.cycles.use_denoising=True
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=784,455,100
s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("Inspection grey")
s.world.use_nodes=True
bg=s.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value=(.42,.42,.42,1)
bg.inputs["Strength"].default_value=.42
m=bpy.data.materials.new("Matte neutral")
m.use_nodes=True
bsdf=m.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value=(.4,.4,.4,1)
bsdf.inputs["Roughness"].default_value=.8
for obj in list(s.objects):
    if obj.type=="MESH":
        obj.scale=(.01,)*3
        obj.material_slots[0].material=m


def point(x,y,z):
    return Vector((x/100,-y/100,z/100))


centre=point(215,-240,76)
for name,delta,power,size in (("Key",(-1.2,-1.5,1.35),170,1.2),("Skim",(.7,1.5,1.55),190,1.5),
                               ("Fill",(1.6,-1.0,.50),40,1.1)):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power; data.size=size
    lamp=bpy.data.objects.new(name,data)
    s.collection.objects.link(lamp)
    lamp.location=centre+Vector(delta)
    lamp.rotation_euler=(centre-lamp.location).to_track_quat("-Z","Y").to_euler()
data=bpy.data.cameras.new("Study")
data.type="ORTHO"
cam=bpy.data.objects.new("Study",data)
s.collection.objects.link(cam); s.camera=cam
folder=OUT/"clay";folder.mkdir(exist_ok=True)
for name,at,eye,span in (
    ("foot-oblique",(213,-240,77),(292,5,196),2.62),
    ("overhead",(215,-240,78),(215,-239,400),2.62),
    ("shoulder-reverse",(165,-239,83),(77,-56,164),1.75),
):
    target=point(*at);cam.location=point(*eye)
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    data.ortho_scale=span
    s.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)
