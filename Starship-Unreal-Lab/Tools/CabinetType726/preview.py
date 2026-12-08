from pathlib import Path
from math import radians,cos,sin
from mathutils import Vector
import bpy
out=Path(bpy.data.filepath).parent
s=bpy.context.scene
s.render.film_transparent=False
s.render.threads_mode='FIXED'
s.render.threads=6
s.cycles.samples=6
camera=s.camera
for name in ('aisle','service'):
    eye=Vector((-30,-746.56,166)) if name=='aisle' else Vector((0,-166.56,168))
    yaw,pitch=map(radians,(-176.099506,-2.726177))
    target=eye+Vector((-cos(pitch)*sin(yaw),-cos(pitch)*cos(yaw),sin(pitch))) if name=='aisle' else Vector((0,5.44,140))
    camera.location=eye
    camera.rotation_euler=(target-eye).to_track_quat('-Z','Y').to_euler()
    camera.data.angle=radians(76)
    s.render.filepath=str(out/('adjusted-A-'+name+'.png'))
    bpy.ops.render.render(write_still=True)
