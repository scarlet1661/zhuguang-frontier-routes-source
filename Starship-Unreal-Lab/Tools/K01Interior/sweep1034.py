"""Sweep the client pivots against the authored geometry, retained door and measured frames."""
import sys,bpy,numpy as np,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree as Tree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface1030 import transforms,load_meshes
dst=Path(sys.argv[sys.argv.index('--')+1]);root=dst.parents[1]
meta=json.loads((dst.parent/'changes.json').read_bytes())
hinges={'Oven leaf':([-101.7,-195.70,21],0,-87),'Locker leaf':([-66.3,-196.95,21],2,88),'High left':([-139.65,-211.65,164.8],2,86),'High right':([9.65,-211.65,164.8],2,-86),'Cold leaf':([-153.7,-196.45,46.4],2,-88)}
geo={}
def add(n,g,v,f):
    a=v.min(0);b=v.max(0)
    if (a> [33,-106,225]).any() or (b<[-225,-243,11]).any():return
    geo[n]=(g,v,f,a,b,Tree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True))
for q in meta['changes']:
    o=bpy.data.objects[q['object']]
    o.data.calc_loop_triangles()
    add(o.name,q['zone'],np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*[1,-1,1],np.array([p.vertices[:] for p in o.data.loop_triangles]))
d=load_meshes(root.with_name('K01Interior1030'))
for s in ['cookmap','cookmap2','utensil']:
    for it in json.loads((root/(s+'-M02R2-H07R2-C02/geometry.json')).read_bytes())['items']:
        if it.get('visible') and it.get('lod0Indices'):d[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
for k,(v,f) in d.items():
    if k.startswith('part_') and k not in meta['retire']:add(k,{'part_00171':'Oven leaf','part_01335':'Cold leaf'}.get(k,''),v,f)
out={}
for name,(pivot,axis,end) in hinges.items():
    stationary=[(k,a,b,t) for k,(g,_,_,a,b,t) in geo.items() if g!=name]
    lo=np.array([e[1] for e in stationary]);hi=np.array([e[2] for e in stationary])
    moving=[(k,v,f) for k,(g,v,f,*_) in geo.items() if g==name];assert moving
    contacts={}
    for ang in range(abs(end)+1):
        t=math.copysign(math.radians(ang),end);c=math.cos(t);s=math.sin(t)
        R=np.array([[1,0,0],[0,c,-s],[0,s,c]]) if axis==0 else np.array([[c,-s,0],[s,c,0],[0,0,1]])
        for k,v,f in moving:
            p=(v-pivot)@R.T+pivot
            indices=np.where(((p.min(0)<hi-.002)&(p.max(0)>lo+.002)).all(axis=1))[0]
            if len(indices):
                bvh=Tree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True)
                for i in indices:
                    j,_,_,tree=stationary[i]
                    if bvh.overlap(tree):contacts.setdefault(k+' / '+j,[]).append(ang)
    out[name]=dict(poses=abs(end)+1,meshes=len(moving),hits={k:[min(v),max(v),len(v)] for k,v in contacts.items()})
    print(name,len(moving),len(contacts))
dst.write_text(json.dumps(out,indent=2))
