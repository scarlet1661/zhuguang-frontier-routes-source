"""Find anything occupying either pressure leaf's actual sliding pocket."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load
from fixture1064_probe import world
src,m,r=load()
seen=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.name.partition(' | ')[0]in m['retire']:continue
    if ob.name not in r and not ob.name.startswith('part_'):continue
    xyz=[ob.matrix_world@Vector(v)for v in ob.bound_box]
    box=[[round(f(v[i]for v in xyz),4)*(-1 if i==1 else 1)for i in range(3)]for f in [min,max]]
    box[0][1],box[1][1]=box[1][1],box[0][1]
    a,b=box
    if a[0]>185.4 or b[0]<-185.4 or a[1]>347.55 or b[1]<323.4 or a[2]>274.5 or b[2]<-.4:continue
    def ident(k):return str(ob.get(k,''))[:180]
    row=dict(name=ob.name,box=box,faces=len(ob.data.polygons),leaf=ident('ship_pose_leaf')or r.get(ob.name,{}).get('movesWith',''),
             parent=ident('ship_id'),path=ident('ship_path'),mats=[t.name for t in ob.data.materials])
    if len(ob.data.vertices)<20 or ob.name.startswith(("part_01114","part_02239","part_02436","part_01148","part_01093")):row['points']=[[round(k,3)for k in v]for v in world(ob)]
    if ob.name.startswith("part_02239"):row['polys']=[[int(i)for i in p.vertices] for p in ob.data.polygons]
    seen.append(row)
(src.parent/'pocket-probe.json').write_text(json.dumps(sorted(seen,key=lambda i:i['name']),indent=1),'utf8')
print('Potential obstacles',len(seen),sum(not i['leaf']for i in seen))
