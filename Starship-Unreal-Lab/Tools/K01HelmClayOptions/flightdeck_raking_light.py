"""Photograph the same final assembly with one sidelight through the port glazing."""
from pathlib import Path
import bpy
from mathutils import Vector

scene=bpy.context.scene
out=Path(bpy.data.filepath).parent
key=next(o for o in scene.objects if o.name.startswith("Cool daylight |"))
key.location=(926,368,335)
key.rotation_euler=(Vector((808,0,116))-key.location).to_track_quat("-Z","Y").to_euler()
key.data.size=96
key.data.energy=2350000
key.data.color=(1,.89,.76)
for ob in scene.objects:
    if ob.type=="LIGHT" and ob not in (key,) and not ob.name.startswith("Bay |"):ob.data.energy*=.48
scene.camera=bpy.data.objects["Above and behind original seat"]
scene.render.resolution_x=1920;scene.render.resolution_y=1080
scene.render.resolution_percentage=100;scene.cycles.samples=40
scene.render.filepath=str(out/"whole-port-light.png")
bpy.ops.render.render(write_still=True)
