"""Inspect real sky reflection and shadow on both cockpit files with one lighting rig."""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

scene=bpy.context.scene
folder=Path(sys.argv[sys.argv.index("--")+1]).resolve()
stage=bpy.data.collections["Photographic stage | hangar shell and practicals"]
stage.hide_render=True
for obj in scene.objects:
    if obj.type!="LIGHT":continue
    if obj.name.startswith("Optics |"):continue
    if obj.name.startswith(("Liner | reading practical","Footwell lamp")):obj.data.energy*=.20
    else:obj.hide_render=True
path=Path(bpy.app.binary_path).parent/("%d.%d"%bpy.app.version[:2])/"datafiles/studiolights/world/sunrise.exr"
im=bpy.data.images.load(str(path),check_existing=True)
world=scene.world.node_tree
nodes=world.nodes;nodes.clear()
output=nodes.new("ShaderNodeOutputWorld")
background=nodes.new("ShaderNodeBackground")
world.links.new(background.outputs[0],output.inputs[0]);background.inputs["Strength"].default_value=1.15
hdr=nodes.new("ShaderNodeTexEnvironment");hdr.image=im
w,h=im.size; pixels=np.empty(w*h*4,dtype=np.float32);im.pixels.foreach_get(pixels)
y,x=np.unravel_index(np.argmax(pixels.reshape(h,w,4)[:,:,:3].sum(axis=2)),(h,w))
azimuth=(.5-(x+.5)/w)*math.tau
turn=nodes.new("ShaderNodeMapping");turn.inputs["Rotation"].default_value[2]=azimuth-math.radians(52)
coord=nodes.new("ShaderNodeTexCoord")
world.links.new(coord.outputs["Generated"],turn.inputs["Vector"])
world.links.new(turn.outputs[0],hdr.inputs["Vector"]);world.links.new(hdr.outputs[0],background.inputs[0])
camera=bpy.data.cameras.new("Daylight | same inspection eye")
obj=bpy.data.objects.new(camera.name,camera);scene.collection.objects.link(obj)
seat_portrait="--seat" in sys.argv[sys.argv.index("--")+2:]
eye,target,hfov=((831,109,173),(714,0,110),83) if seat_portrait else ((644,0,233),(855,0,129),94)
obj.location=eye;obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
camera.sensor_fit="HORIZONTAL"; camera.angle=math.radians(hfov);camera.clip_start=.15;camera.clip_end=7500
scene.camera=obj;scene.render.engine="CYCLES"
prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for device in prefs.devices:device.use=device.type=="OPTIX"
    scene.cycles.device="GPU"
scene.cycles.samples=72;scene.cycles.use_denoising=True
scene.render.resolution_x=2048;scene.render.resolution_y=1152;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.filepath=str(folder)
bpy.ops.render.render(write_still=True)
