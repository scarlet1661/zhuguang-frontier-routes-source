"""Four studio views of the editable postcard frame; all rendering is CPU-only."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

folder=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/berth-postcard-c"
bpy.ops.wm.open_mainfile(filepath=str(folder/"K01-Berth-Postcard-C.blend"))
scene=bpy.context.scene
center=Vector((1.15,3.056,1.73))
for obj in scene.objects:
    obj.scale=(.01,)*3
for name,value,rough in (("mat_0021",.64,.81),("mat_0002",.285,.36)):
    mat=bpy.data.materials[name]
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(value,value,value,1)
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=.32 if name=="mat_0002" else 0.
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=670
scene.render.resolution_y=440
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.exposure=-1.1
scene.world=bpy.data.worlds.new("Postcard frame studio")
scene.world.use_nodes=True
world=scene.world.node_tree.nodes.get("Background")
world.inputs["Color"].default_value=(.23,.26,.27,1)
world.inputs["Strength"].default_value=.6
def light(name,offset,power,size):
    data=bpy.data.lights.new(name,"AREA")
    data.energy,data.size=power,size
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=center+Vector(offset)
    obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
light("Broad top left",(-.45,-.62,.84),36,.53)
light("Opposite edge",(.68,-.31,.22),24,.32)
light("Return and hooks",(.1,.55,.55),52,.48)
data=bpy.data.cameras.new("Frame camera")
data.type="ORTHO";data.clip_start=.002
cam=bpy.data.objects.new(data.name,data)
scene.collection.objects.link(cam);scene.camera=cam
out=folder/"grey";out.mkdir(exist_ok=True)
for name,offset,look,span in [
        ("01-front-three-quarter",(-.12,-.66,.22),(0,0,0),.58),
        ("02-along-wall",(.74,-.20,.10),(0,0,0),.65),
        ("03-corner",(-.24,-.20,.31),(-.145,0,.121),.16),
        ("04-back",(.21,.62,.22),(0,0,0),.57)]:
    target=center+Vector(look)
    cam.location=target+Vector(offset)
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    data.ortho_scale=span
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
