"""Section the moving leaf before choosing optics. Output in ship centimetres."""
from pathlib import Path
import json,bpy,sys
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import bvh,world
from hab1072 import load
src,m,r=load()
stock={}
shape={}
claim=set()
for side in ('aft','forward'):
    row=r['H02 | airlock door | '+side+' leaf viewport ring, dark glass and bolts']
    for support in row['support']:claim.add(support)
for o in bpy.context.scene.objects:
    if o.type!='MESH' or o.name.partition(' | ')[0]in m['retire'] or not o.name.startswith('part_'):continue
    bb=[o.matrix_world@Vector(v) for v in o.bound_box]
    if 1090<=int(o.name[5:10])<=1154 or 2434<=int(o.name[5:10])<=2442:
        def axes(fn):return [round(fn(a[i] for a in bb),3) for i in range(3)]
        shape[o.name]=dict(bounds=[axes(min),axes(max)],faces=len(o.data.polygons),parent=o.parent.name if o.parent else None,keys=str(list(o.keys()))[:102],materials=[a.name for a in o.data.materials])
    if min(q.y for q in bb)>-323. or max(q.y for q in bb)<-400.:continue
    if not (min(q.x for q in bb)<190 and max(q.x for q in bb)>-190 and min(q.z for q in bb)<170 and max(q.z for q in bb)>110):continue
    stock[o.name]=bvh(o)
result=dict(layers=shape)
for side,x in [('aft',-45),('forward',45)]:
    hits={}
    for u,z in [(x+i,160)for i in (0,46,60,97,129)]:
        take=[]
        for n,tree in stock.items():
            loc,norm,i,d=tree.ray_cast(Vector((u,-310,z)),Vector((0,-1,0)),120)
            if loc is not None:take.append((round(-loc.y,4),n))
        hits[str(u)+','+str(z)]=sorted(take)
    result[side]=hits
print('SECTION',claim,'hits',list(result['forward'].values())[:6])
(src.parent/'leaf1079-sections.json').write_text(json.dumps(result,indent=1),'utf8')
