"""Render an orbit of the actual freestanding chair. Run on the saved editable studio."""
import argparse
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import bpy
from mathutils import Vector

arg=argparse.ArgumentParser()
arg.add_argument("--video",type=Path,required=True)
out=arg.parse_args(sys.argv[sys.argv.index("--")+1:]).video.resolve()
sc=bpy.context.scene;camera=sc.camera
assert camera.name.startswith("Workshop") and bpy.data.objects.get("Seat works | fixed carriage index rack")
prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for device in prefs.devices:device.use=device.type=="OPTIX"
    sc.cycles.device="GPU"
sc.render.resolution_x=1080;sc.render.resolution_y=900
sc.cycles.samples=20;sc.render.use_persistent_data=True
sc.render.image_settings.file_format="JPEG";sc.render.image_settings.quality=94
camera.data.angle=math.radians(37.6)
fps=24;frames=168;target=Vector((714,0,90))
part=out.with_suffix(".part.mp4")
with tempfile.TemporaryDirectory(dir=out.parent,prefix="orbit-frames-") as temp:
    frame=Path(temp)/"view.jpg";sc.render.filepath=str(frame)
    encoder=subprocess.Popen([shutil.which("ffmpeg"),"-nostdin","-loglevel","error","-y",
        "-f","image2pipe","-framerate",str(fps),"-vcodec","mjpeg","-i","pipe:0","-an","-c:v","libx264",
        "-preset","fast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(part)],
        stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            t=i/(frames-1)
            u=t-.075*math.sin(t*math.tau)/math.tau
            a=-.70+u*math.tau
            camera.location=(714+350*math.cos(a),350*math.sin(a),163+17*math.cos(a))
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
            bpy.ops.render.render(write_still=True)
            encoder.stdin.write(frame.read_bytes())
    finally:
        encoder.stdin.close()
        result=encoder.wait()
    if result:raise RuntimeError("FFmpeg failed to encode the orbit")
part.replace(out)
