"""Identify the feature under the measured player-camera ray on the editable scene."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
folder=Path(bpy.data.filepath).parent
root=folder.parent
zone=folder.name
p=root/('flange67-M02R2-'+zone+'-C02')/'haven/1080/phase-108.json'
rows=json.loads(p.read_bytes())['presentationMetrics']['samples']
reference=zone.split('66A',1)[0]
earlier=root/('strip65bounce-M02R2-'+reference+'-C02')/'haven/1080/phase-108.json'
rows+=json.loads(earlier.read_bytes())['presentationMetrics']['samples']
import re
def numbers(v):return [float(x) for x in re.findall(r'[-+]?[\d.]+',v)]
hits={}
for name,px,py in [('entry-opposite',182,758),('entry-context',1460,597),('entry-fixing',1736,776)]:
    row=next(r for r in rows if r['view']==name)
    eye=Vector(numbers(row['eye']));pitch,yaw,roll=map(math.radians,numbers(row['rotation']))
    fw=Vector((math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)))
    right=Vector((-math.sin(yaw),math.cos(yaw),0))
    up=fw.cross(right); scale=math.tan(math.radians(row['fov']/2))/960
    direction=(fw+(px+.5-960)*scale*right+(540-py-.5)*scale*up).normalized()
    eye.y=-eye.y;direction.y=-direction.y
    hit,point,_,_,obj,_=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),eye,direction,distance=400)
    hits[name]=dict(pixel=[px,py],object=obj.name if hit else None,point=list(point) if hit else None)
(folder/'entry-feature-ray.json').write_text(json.dumps(hits,indent=1))
print('Author mesh picks',hits)
