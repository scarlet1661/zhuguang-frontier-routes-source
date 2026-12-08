"""Oblique native-mesh detail of the forward mounting foot, gasket and cowl."""
from pathlib import Path
import bpy
from math import radians
from mathutils import Vector

scene=bpy.context.scene
out=Path(bpy.data.filepath).parent
cam=bpy.data.cameras.new("Inspection | sill return")
o=bpy.data.objects.new(cam.name,cam);scene.collection.objects.link(o)
o.location=(830,19,184)
o.rotation_euler=(Vector((902,71,146))-o.location).to_track_quat("-Z","Y").to_euler()
cam.sensor_fit="HORIZONTAL";cam.angle=radians(37);cam.clip_end=6500
scene.camera=o;scene.render.resolution_x=1600;scene.render.resolution_y=900
scene.render.resolution_percentage=100;scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.filepath=str(out/"window-foot.png");bpy.ops.render.render(write_still=True)
