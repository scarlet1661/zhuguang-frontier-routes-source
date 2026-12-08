"""Render a controlled gray-material A/B with the normal berth camera."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


study=Path(bpy.data.filepath).parent
out=study.parents[1]/'Transfer622'
proposal=json.loads((out/'mount.json').read_bytes())
scene=bpy.context.scene
scene.camera=bpy.data.objects['berth-wide']
scene.cycles.device='CPU'
scene.cycles.samples=18
scene.render.threads_mode='FIXED'
scene.render.threads=4
# In the saved study the new wall is selected. Make both A/B passes use
# identical geometry even if the last preview had hidden it.
bpy.data.objects['North wall - quarry to mouth'].hide_render=False
flip=Vector((1.,-1.,1.))
def spot(name,mount,aim,cd,inner,outer,radius,rgb):
    light=bpy.data.lights.new(name,'SPOT')
    # Only relative lighting is compared on the neutral surface. Keep one
    # fixed energy scale for every light, without changing scene exposure.
    light.energy=.45*cd
    light.color=rgb
    light.spot_size=math.radians(2*outer)
    light.spot_blend=(math.cos(math.radians(inner))-math.cos(math.radians(outer)))/(1-math.cos(math.radians(outer)))
    light.shadow_soft_size=.25
    light.use_custom_distance=True
    light.cutoff_distance=radius
    ob=bpy.data.objects.new(name,light)
    scene.collection.objects.link(ob)
    ob.location=Vector(mount)*flip
    ob.rotation_euler=((Vector(aim)-Vector(mount))*flip).to_track_quat('-Z','Y').to_euler()
    return ob


spot('South bin lamp',(100,-122,84.94),(74,-91,25),30000,18,32,114,(1,.85,.68))
spot('North transfer lamp',(30,73,33.45),(-8,108,14),7500,17,35,82,(.86,.92,1))
side=spot('West column study',proposal['emitter'],proposal['aim'],proposal['cd'],
    proposal['innerDegrees'],proposal['outerDegrees'],proposal['radiusM'],(.86,.92,1))
for state in ['existing','side']:
    side.hide_render=state=='existing'
    scene.render.filepath=str(out/(state+'-clay.png'))
    bpy.ops.render.render(write_still=True)
