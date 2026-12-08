"""Render the revised assembly under the same three cameras used to derive the design views."""
import json
from pathlib import Path
import runpy
import sys
from mathutils import Vector
import bpy
here=Path(__file__).resolve().parent
sys.argv.append('--recess854')
a=runpy.run_path(str(here.parent/'K01Access850/grey.py'))
scene,cam=a['scene'],a['cam']
out=a['out']
views=json.loads((out.parents[1]/'K01Flush853/review/recess-multiview/cameras.json').read_bytes())
scene.render.resolution_x,scene.render.resolution_y=1100,750
for mat,level in zip(a['palette'],(.42,.31,.14,.045)):
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(level,level,level,1)
for name,row in views.items():
    target=Vector(row['lookAtBlenderM'])
    cam.data.type='PERSP';cam.data.lens=row['lensMm'];cam.data.sensor_width=row['sensorWidthMm']
    cam.location=Vector(row['eyeBlenderM'])
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    for light,offset in zip(a['lights'],[(1,-3.5,6),(-4,-2,2),(2,4,5)]):
        light.location=target+Vector(offset)
        light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/('assembly-'+name+'.png'))
    bpy.ops.render.render(write_still=True)

