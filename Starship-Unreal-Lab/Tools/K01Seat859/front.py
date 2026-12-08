"""Identify which existing part projects on either side of the window in the front clay view."""
from pathlib import Path
import sys
import json
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
source=HERE.parent/'K01Access850/grey.py'
baseline='--before' in sys.argv
sys.argv.append('--fold858' if baseline else '--seat859')
ctx={'__file__':str(source),'__name__':'front_setup'}
exec(compile(source.read_text(encoding='utf-8').split('for name,zone,aim,axis,scale in')[0],str(source),'exec'),ctx)
scene,cam=ctx['scene'],ctx['cam']
r=HERE.parents[1]/'Automation/Evidence'
row=json.loads((r/'K01Flush853/review/recess-multiview/cameras.json').read_bytes())['front']
scene.render.resolution_x,scene.render.resolution_y=1100,750
cam.data.type='PERSP';cam.data.lens=row['lensMm'];cam.data.sensor_width=row['sensorWidthMm']
cam.location=Vector(row['eyeBlenderM'])
cam.rotation_euler=(Vector(row['lookAtBlenderM'])-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
out=r/'K01Seat859/review'
target=Vector(row['lookAtBlenderM'])
for light,offset in zip(ctx['lights'],[(1,-3.5,6),(-4,-2,2),(2,4,5)]):
    light.location=target+Vector(offset)
    light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
for mat,level in zip(ctx['palette'],(.42,.31,.14,.045)):
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(level,level,level,1)

def hit(x,y):
    f=cam.data.view_frame(scene=scene)
    start=cam.matrix_world.translation
    a=(x+.5)/1100.;b=(y+.5)/750.
    point=(f[3]*(1-a)+f[0]*a)*(1-b)+(f[2]*(1-a)+f[1]*a)*b
    ok,p,n,face,obj,_=scene.ray_cast(deps,start,(cam.matrix_world@point-start).normalized())
    return (obj.name,tuple(round(c,2) for c in p),face) if ok else ('empty',(),-1)
if not baseline:
    hits = [hit(x,350) for x in (185,914)]
    assert all(name=='part_02484' for name,_,_ in hits)
    (out/'front-overlap.json').write_text(json.dumps({'camera':'front','hits':hits}),encoding='utf-8')
# At this distance the glass, supports and nose remain entirely in the view;
# the aft shoulder (at ship X ~ -9.5m) is outside the far plane.
cam.data.clip_end=19.0
scene.render.filepath=str(out/('front-cockpit-'+('before' if baseline else 'after')+'.png'))
bpy.ops.render.render(write_still=True)

