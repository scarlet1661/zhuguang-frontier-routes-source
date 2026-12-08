"""Photograph the same physical model on cabin practicals in a darkened berth."""
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

scene=bpy.context.scene
for ob in scene.objects:
    if ob.type!="LIGHT":continue
    if "crew_reading_lights_at_berth" in scene:
        if ob.name.startswith("Liner | reading practical"):
            ob.data.energy*=scene["crew_reading_lights_at_berth"]
            continue
        if ob.name.startswith("Footwell lamp"):
            ob.data.energy*=.32
            continue
        if ob.name.startswith(("Port roof softbox","Starboard fill","Diffuse face illumination","Axial rim")):
            ob.data.energy*=.045
            continue
    if ob.name.startswith(("Footwell lamp","Liner | reading practical")):
        continue
    if ob.name.startswith("Dock | broad doorway bounce"):
        ob.data.energy*=.24
    elif ob.name.startswith("Cool daylight"):
        ob.data.energy*=.14
    elif ob.name.startswith("Bay | side door"):
        ob.data.energy*=.046
    else:
        ob.data.energy*=.18
background=next(n for n in scene.world.node_tree.nodes if n.type=="BACKGROUND")
background.inputs["Strength"].default_value*=.26
if "crew_reading_lights_at_berth" in scene:
    lens=next(o for o in scene.objects if o.name.startswith("Headliner | frosted lens")).data.materials[0]
    bulb=next(n for n in lens.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    bulb.inputs["Emission Strength"].default_value*=scene["crew_reading_lights_at_berth"]

# Photometric comparison photographs are taken by cabin_portraits first.
# This additional view records a genuine change in lighting, not a graded frame.
cam=bpy.data.cameras.new("Seated bay | centre aisle")
ob=bpy.data.objects.new(cam.name,cam);scene.collection.objects.link(ob)
ob.location=(644,0,233)
ob.rotation_euler=(Vector((855,0,129))-ob.location).to_track_quat("-Z","Y").to_euler()
cam.sensor_fit="HORIZONTAL";cam.angle=math.radians(94);cam.clip_start=.15;cam.clip_end=7500
scene.camera=ob
scene.render.engine="CYCLES"
prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for device in prefs.devices:device.use=device.type=="OPTIX"
    scene.cycles.device="GPU"
scene.cycles.samples=72;scene.cycles.use_denoising=True
scene.render.resolution_x=2304;scene.render.resolution_y=1296;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(Path(bpy.data.filepath).parent/"berth-evening.png")
bpy.ops.render.render(write_still=True)
