"""Fixed-view cutaway of the animation saved in the editable Blender scene."""
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
p=Path(bpy.data.filepath).parent/'review'/'motion-frames';p.mkdir(exist_ok=True)
s=bpy.context.scene;s.cycles.samples=4;s.render.resolution_percentage=56
s.render.image_settings.file_format='PNG'
cam=s.camera
target=Vector((0.09,0,-.02));cam.location=target+Vector((.43,-1,.33)).normalized()*4.3
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=3.45
for f in range(1,82,4):
    s.frame_set(f);s.render.filepath=str(p/(f'{f:02d}.png'));bpy.ops.render.render(write_still=True)
