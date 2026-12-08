"""Equirectangular survey at the retained seated pilot eye; same scene and exposure."""
from pathlib import Path
import bpy

scene=bpy.context.scene
pilot=bpy.data.objects["K01 normal seated view"]
camera=pilot.copy();camera.data=pilot.data.copy()
camera.name="K01 | seated 360 inspection";scene.collection.objects.link(camera)
camera.data.type="PANO";camera.data.panorama_type="EQUIRECTANGULAR"
camera.data.clip_start=.15;camera.data.clip_end=7500
scene.camera=camera
scene.render.resolution_x=5760;scene.render.resolution_y=2880
scene.render.resolution_percentage=100
prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for d in prefs.devices:d.use=d.type=="OPTIX"
    scene.cycles.device="GPU"
scene.cycles.samples=48;scene.cycles.use_denoising=True
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(Path(bpy.data.filepath).parent/"seated-360.png")
bpy.ops.render.render(write_still=True)
