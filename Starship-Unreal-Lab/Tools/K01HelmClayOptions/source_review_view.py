"""Reference-framing render from the same K-01 eye, tilted down for comparison."""
import json
import math
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene=bpy.context.scene
out=Path(bpy.data.filepath).parent
eye=bpy.data.objects["K01 normal seated view"]
screen=bpy.data.objects["mfd-0-attitude"]
corners=[screen.matrix_world@v.co for v in screen.data.vertices]
centre=sum(corners, Vector())/4
camera=eye.copy()
camera.data=eye.data.copy()
scene.collection.objects.link(camera)
camera.rotation_euler=(centre-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.angle=math.radians(125)
scene.camera=camera
bpy.context.view_layer.update()
uvs=[world_to_camera_view(scene,camera,pt) for pt in corners]
xy=[[u.x*scene.render.resolution_x,(1-u.y)*scene.render.resolution_y] for u in uvs]
(out/"reference-framing.json").write_text(json.dumps(xy))
scene.cycles.samples=12
scene.render.filepath=str(out/"reference-lens.png")
bpy.ops.render.render(write_still=True)
