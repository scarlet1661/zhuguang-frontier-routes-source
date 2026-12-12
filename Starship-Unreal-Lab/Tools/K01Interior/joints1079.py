"""Independent triangle and travel checks at each modified leaf, also the new bedding group."""
import sys,json
import bpy
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load
src,m,rows=load()
zones=tuple(k for k in ('door79','berth78') if k in m)
doors=set(m.get('door79',{}).get('made',[]))
berth=set(m.get('berth78',{}).get('new',[]))
cove=set(m.get('cove85',{}).get('made',[]))
check=doors|berth|cove
assert check
def lid(n):
    return rows[n].get('movesWith','') if n in rows else str(bpy.data.objects[n].get("ship_pose_leaf","")) if n in bpy.data.objects else ""
def shape(obj):
    verts=[obj.matrix_world@v.co for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    f=[tuple(t.vertices) for t in obj.data.loop_triangles]
    return verts,f
def bounds(vs):
    return [[fn(v[k] for v in vs) for k in range(3)] for fn in [min,max]]
def near(a,b,margin=.0001):
    return all(min(a[1][j],b[1][j])-max(a[0][j],b[0][j])>=-margin for j in range(3))
def shifted(bb,x):
    return [[a[0]+x,*a[1:]] for a in bb]
def tree(q):
    return BVHTree.FromPolygons(q[0],q[1],all_triangles=True,epsilon=0.)
from native1079 import digest,readback
native=readback()
if cove:
    import numpy as np
    from surface1030 import transforms
    from hab1072 import read,sha
    base=src.parent.parent
    for fn,ids,expected in [
        (base.with_name('K01Interior1030')/'mesh-M02R2-H02R1/geometry.json',[199,1301],
         '4296eea0cc974d63bd18200bb33efa0c0df396e7601b4c5878386b21300356bb'),
        (base/'probe37-M02R2-H08R3DHab14F-C02/geometry.json',[1003,1009,1025,1031,1041],
         '0016be7ba785137469c3f1acb9ad5e8d54e5702e8acb72b6b37929b741f45858')]:
        assert sha(fn)==expected
        need={'part_%05d'%i for i in ids}
        for item in read(fn)['items']:
            if item['queryId'] in need and item.get('visible') and item.get('lod0Indices'):
                native[item['queryId']]=(transforms(item)*[1,-1,1],np.asarray(item['lod0Indices']).reshape(-1,3))
                need.remove(item['queryId'])
        assert not need
names={}
bounds0={}
for ob in bpy.context.scene.objects:
    name=ob.name
    part=name.partition(' | ')[0]
    if ob.type!='MESH' or part in m['retire'] or (name not in rows and not name.startswith('part_')):continue
    bounds0[name]=bounds([ob.matrix_world@Vector(q) for q in ob.bound_box])
for key,(v,f) in native.items():
    if key in m['door79'].get('backingMoves',{}):
        v[:,1]+=m['door79']['backingMoves'][key]
    if key in m['retire']:continue
    name=next((n for n in bounds0 if n.startswith(key+' | ')),key+' | shipped')
    names[name]=key
    bounds0[name]=[v.min(0).tolist(),v.max(0).tolist()]
assert check.issubset(bounds0)
meshes={}
def get(n):
    if n not in meshes:
        if n in names:
            a,ix=native[names[n]]
            v,f=[Vector(row)for row in a],ix.tolist()
        else:v,f=shape(bpy.data.objects[n])
        meshes[n]=v,f,tree((v,f))
    return meshes[n]
def split(a,b,eps=.0003):
    normal=(a[1]-a[0]).cross(a[2]-a[0]).normalized()
    vals=[normal.dot(v-a[0]) for v in b]
    return min(vals)<-eps and max(vals)>eps
def collisions(m1,m2):
    hits=m1[2].overlap(m2[2])
    through=0
    spot=None
    for i,j in hits:
        a=[m1[0][k] for k in m1[1][i]]
        b=[m2[0][k] for k in m2[1][j]]
        if split(a,b) and split(b,a):
            through+=1
            if not spot:spot=[round(x,4) for x in (sum(a,Vector())/3)]
    return through,spot,len(hits)
notes=dict(runtimeSource=digest,runtimeOverrides=sorted(names.values()),model=m['modelSHA256'],toleranceCm=.0003,units="Blender cm, -y starboard",test="triangle crossings excluding seating and coplanar contact",pairs=0,crossings=[],touches={},sweep={})
under=m.get('door79',{}).get('leaves',{})
for n in sorted(check):
    bb=bounds0[n]
    for other,target in bounds0.items():
        if other==n or (other in check and other<n) or not near(bb,target):continue
        notes['pairs']+=1
        hits,location,contact=collisions(get(n),get(other))
        if hits:
            notes['crossings'].append([n,other,hits,location])
        elif contact:notes['touches'][n+' :: '+other]=contact
if doors:
    for leaf,sign in [('n01115',-1),('n01127',1)]:
        members=sorted(n for n in bounds0 if lid(n)==leaf)
        fixed={n:bb for n,bb in bounds0.items() if not lid(n)}
        # The original centre post, control plates and mouldings stay in this test.
        # The new recessed metal in the volume of the old blank is bounded by that blank.
        info=dict(moving=members,samples=10 if src.stem.endswith("79A") else 96,parts=len(members),step=1,pairs=0,netJambCm=999.,hits=[])
        for n in members:
            
            bb=bounds0[n]
            projected=shifted(bb,sign*95)
            v=[[min(x,y)for x,y in zip(bb[0],projected[0])],[max(x,y)for x,y in zip(bb[1],projected[1])]]
            corridor={b:t for b,t in fixed.items() if near(v,t)}
            for b,target in fixed.items():
                if 'jamb' in b and bb[1][1]<target[0][1] and target[1][2]>=bb[0][2] and target[0][2]<=bb[1][2]:
                    info['netJambCm']=min(info['netJambCm'],target[0][1]-bb[1][1])
            for ix in ([0,1,5,15,32,48,60,79,90,95] if src.stem.endswith("79A") else range(96)):
                x=sign*ix
                shiftedbb=shifted(bb,x)
                qs=[n2 for n2,bt in corridor.items() if near(shiftedbb,bt)]
                if not qs:continue
                aa,ff,_=get(n)
                a=[v+Vector((x,0,0)) for v in aa]
                moving=a,ff,tree((a,ff))
                for b in qs:
                    info['pairs']+=1
                    hits,pct,ct=collisions(moving,get(b))
                    if hits:info['hits'].append([ix,n,b,hits,pct])
        notes['sweep'][leaf]=info
print('CROSSINGS',notes['pairs'],len(notes['crossings']),notes['crossings'][:4])
print('SWEEP',[(k,v['pairs'],len(v['hits']),v['netJambCm'],v['hits'][:1]) for k,v in notes['sweep'].items()])
(src.parent/'joints1079.json').write_text(json.dumps(notes,ensure_ascii=False,indent=1),'utf8')
assert not notes['crossings'] and not any(v['hits'] for v in notes['sweep'].values())
