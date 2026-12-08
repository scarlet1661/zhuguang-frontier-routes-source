"""Neutral assembly, upholstered corner and exposed bed tray, from the candidate scene."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

OUT=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/turned-back-b/mattress-and-deck-r1"
level_head="--level-head" in sys.argv
if level_head:
    OUT=OUT.parent/"level-head-r2"
scene_file="K01-Bunk-Level-Head-R2.blend" if level_head else "K01-Bunk-Mattress-Deck-R1.blend"
bpy.ops.wm.open_mainfile(filepath=str(OUT/scene_file))
s=bpy.context.scene
s.render.engine="CYCLES"
s.cycles.device="CPU"
s.cycles.samples=12
s.cycles.use_denoising=True
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=900,520,100
s.view_settings.view_transform="AgX"
s.view_settings.exposure=-.38
s.world=bpy.data.worlds.new("Neutral inspection world")
s.world.use_nodes=True
s.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.5,.5,.5,1)
s.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.55
materials={}
for name,value,rough in (("fabric",.47,.83),("welt",.56,.8),("tray",.31,.48)):
    m=bpy.data.materials.new("Study "+name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(value,value,value,1)
    shader.inputs["Roughness"].default_value=rough
    materials[name]=m
for obj in s.objects:
    if obj.type=="MESH":
        obj.scale=(.01,)*3
        which="tray" if obj.name=="part_00146" else "welt" if obj.name=="part_01411" else "fabric"
        for slot in obj.material_slots:
            slot.material=materials[which]


def cm(x,y,z):
    return Vector((x/100,-y/100,z/100))


c=cm(205,-240,74)
for name,offset,energy,size in (("Key",(-1.3,-1.25,1.7),185,1.35),
                                 ("Rim",(.8,1.35,1.8),210,1.5),("Fill",(1.9,-.9,.58),48,1.0)):
    d=bpy.data.lights.new(name,"AREA"); d.energy=energy; d.size=size
    obj=bpy.data.objects.new(name,d);s.collection.objects.link(obj)
    obj.location=c+Vector(offset);obj.rotation_euler=(c-obj.location).to_track_quat("-Z","Y").to_euler()
cam_data=bpy.data.cameras.new("Review");cam_data.type="ORTHO"
cam=bpy.data.objects.new("Review",cam_data);s.collection.objects.link(cam);s.camera=cam
folder=OUT/"clay";folder.mkdir(exist_ok=True)
views=[
    ("assembled",(214,-241,53),(109,-37,189),3.28,None),
    ("upholstered-corner",(122,-226,74),(38,-79,133),.98,{"part_00146","part_00147","part_01411"}),
    ("under-mattress",(214,-243,51),(81,-55,217),3.18,{"part_00146"})]
if level_head:
    views[1]=("tray-head-oblique",(108,-244,59),(18,-131,109),1.48,{"part_00146"})
for name,look,eye,width,show in views:
    for obj in s.objects:
        if obj.type=="MESH":
            obj.hide_render=show is not None and obj.name not in show
    cam.location=cm(*eye);cam.rotation_euler=(cm(*look)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam_data.ortho_scale=width;s.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)
