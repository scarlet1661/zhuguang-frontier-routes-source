"""Sweep five measured plungers against trim, engravings and neighboring button boots."""
import json,sys,bpy,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load
src,m,rows=load()
def tree(v,f):
    return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True,epsilon=0.)
def bounds(v):
    return np.stack((v.min(0),v.max(0)))
def near(a,b,gap):
    return (np.minimum(a[1],b[1])-np.maximum(a[0],b[0])>gap).all()
summary={}
for spec in m["plungers"]:
    n=np.array(spec['normal'])
    c=np.array(spec['centreCm'])
    data={}
    for name,r in rows.items():
        if not near([c-6,c+6],np.array([r['boundsMin'],r['boundsMax']]),-.01):continue
        o=bpy.data.objects[name]
        v=np.array([list(o.matrix_world@q.co) for q in o.data.vertices])*[1,-1,1]
        o.data.calc_loop_triangles()
        f=[q.vertices[:] for q in o.data.loop_triangles]
        data[name]=(v,f,bounds(v),tree(v,f))
    hits={}
    for i in range(25):
        for name in spec['moves']+[spec['guide']]:
            if name==spec['guide'] and i:continue
            v,f,b,t=data[name]
            a=v if name==spec['guide'] else v-i/24*spec["depthCm"]*n
            box=bounds(a)
            moving=tree(a,f)
            for other,(q,_,qb,qt) in data.items():
                if other in spec['moves'] or other==name or not near(box,qb,.0009):continue
                if np.ptp(np.r_[((a-c)@n).max(),((q-c)@n).min()])<.0008:continue
                if min(((a-c)@n).max(),((q-c)@n).max())-max(((a-c)@n).min(),((q-c)@n).min())<=.0007:continue
                if moving.overlap(qt):
                    hits.setdefault(name.split(' | ')[-1]+' / '+other,[]).append(i)
    print(spec['name'],len(data),hits)
    summary[spec['name']]=dict(tests=25,near=len(data),hits=hits)
(src.parent/'plunger-sweep.json').write_text(json.dumps(dict(source=m['modelSHA256'],items=summary),indent=1))
assert len(summary)==5 and all(not v['hits'] for v in summary.values())
