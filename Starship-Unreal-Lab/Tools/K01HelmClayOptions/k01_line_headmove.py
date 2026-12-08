"""Look across the laminated screens and foot controls under fixed berth lights."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
folder=Path(sys.argv[sys.argv.index("--")+1]).resolve()
folder.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for d in prefs.devices:d.use=d.type=="OPTIX"
    scene.cycles.device="GPU"
scene.render.engine="CYCLES"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=1280
scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
cam_data=bpy.data.cameras.new("Seated inspection lean")
cam=bpy.data.objects.new(cam_data.name,cam_data)
scene.collection.objects.link(cam)
scene.camera=cam
cam_data.angle=math.radians(79)
cam_data.sensor_fit="HORIZONTAL";cam_data.clip_start=.2;cam_data.clip_end=7500
for i in range(61):
    t=i/60
    f=t*t*(3-2*t)
    eye=Vector((735+12*f,-12+23*f,168-5.5*f))
    focus=Vector((837,1+4*f,104+2*f))
    cam.location=eye
    cam.rotation_euler=(focus-eye).to_track_quat("-Z","Y").to_euler()
    for prop in ("location","rotation_euler"):cam.keyframe_insert(data_path=prop,frame=i+1)
scene.frame_start=1;scene.frame_end=61;scene.render.fps=24
scene.render.filepath=str(folder/"frame-")
bpy.ops.render.render(animation=True)
