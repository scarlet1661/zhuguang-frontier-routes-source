"""Check actual exported hardware against the boarding mechanism in drawer-local space."""
import json
from pathlib import Path
import sys
from math import pi,sin,atan2
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01Nozzle832.model import build as io
lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01Access953"
m=out/"model"
rows=json.loads((m/"manifest.json").read_bytes())["parts"]
raw_ids=[281,284,287,409,429,413,433,461,470,375,378,382,328,348,368,371,294,322,332,352,416,436,455,458,464,467,475,478]
raw=io.source.batch_models(lab/"SourceData/FBX/batch_002.fbx",{f"part_{n:05d}" for n in raw_ids})
def get(mesh,origin):
    return mesh["V"][mesh["corners"][io.source.triangles(mesh)]]*[100,-100,100]+origin
stock={int(k[5:]):get(v,io.ORIGINS[k]) for k,v in raw.items()}
import importlib.util
spec=importlib.util.spec_from_file_location("access_maker",Path(__file__).with_name("model.py"))
maker=importlib.util.module_from_spec(spec)
spec.loader.exec_module(maker)
def key(t):return tuple(sorted(tuple(q) for q in t.round(2)))
new={}
for k,r in rows.items():
    n=int(k[-5:])
    original={key(t) for t in stock[n]}
    data=get(io.source.batch_models(m/r["fbx"],{k})[k],io.ORIGINS[f"part_{n:05d}"])
    if n==281:
        stock[n]=data
        fixed=io.Surface()
        for y,side in [(415,-1),(545,1)]:maker.fixed_fork(fixed,y,side)
        new[n]=np.array(fixed.faces)[:,:,:3]
    elif n in (413,433):
        # The entire replacement is within this stock rectangular post. This
        # proves no new overlap against any neighbour for every rigid pose.
        assert np.all(data.min((0,1))>=stock[n].min((0,1))-.002)
        assert np.all(data.max((0,1))<=stock[n].max((0,1))+.002)
        stock[n]=data
    else:
        # Export may change the diagonal of a stock box: recognise all old corners as well.
        verts={tuple(v) for v in stock[n].reshape(-1,3).round(2)}
        new[n]=np.array([t for t in data if not all(tuple(v) in verts for v in t.round(2))])
        assert len(new[n])==len(data)-12,(n,len(new[n]),len(data))
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3-2*t)
def rotate(q,a,c):
    p=q.copy(); d=p[:,:,[0,2]]-c
    co,si=np.cos(a),np.sin(a)
    p[:,:,0]=c[0]+d[:,:,0]*co-d[:,:,1]*si
    p[:,:,2]=c[1]+d[:,:,0]*si+d[:,:,1]*co
    return p
def tree(q):
    return BVHTree.FromPolygons([Vector(v) for v in q.reshape(-1,3)],range_tri[len(q)],all_triangles=True)
range_tri={len(t):[tuple(range(i,i+3)) for i in range(0,3*len(t),3)] for t in [*new.values(),*stock.values()]}
bad={}; angular=atan2(12,20)
for sample,t in enumerate(np.linspace(0,1,161)):
    swing=smooth(.18,.34,t); guard=smooth(.48,.58,t)
    a=pi+(pi-.598030921)*swing
    pivot=np.array([100+12*sin(pi*swing),-11+11*smooth(.65,1,swing)+2*sin(pi*swing)])
    shift=np.array([pivot[0]-100,0,pivot[1]])
    d=pivot-[80,-12]; ang=atan2(d[1],d[0])
    length=np.linalg.norm(d); unit=d/length
    def pose(n,q):
        if n in [281,284,287,475,478]:return q
        if n in [455,458,461,464,467,470]:
            i={455:0,458:1,461:2,464:0,467:1,470:2}[n]
            rest=np.array([80.,-12.])+np.array([np.cos(angular),np.sin(angular)])*(9+(np.hypot(20,12)-18)*i*.5)
            cur=np.array([80.,-12.])+unit*(9+(length-18)*i*.5)
            return rotate(q,ang-angular,rest)+[cur[0]-rest[0],0,cur[1]-rest[1]]
        if n in [413,433,416,436]:
            q=rotate(q,(-pi/2+(.598030921+pi/2)*guard)-.598030921,[103.886878,.377066])
        if n in [328,348,368,371,294,322,332,352]:
            if n in [332,352]:
                q=rotate(q,(-pi/2+(.598030921+pi/2)*guard)-.598030921,[223.88687,-81.37292])
            q=rotate(q,pi*(1-smooth(.34,.48,t)),[220.134296,-66.873962])
        return rotate(q,a+.598030921,[100,0])+shift
    full={n:pose(n,q) for n,q in stock.items()}
    extra={n:pose(n,q) for n,q in new.items()}
    boxes={};trees={}
    def overlap(A,i,B,j):
        qq=[(A,i),(B,j)]
        for g,k in qq:
            ix=(id(g),k)
            if ix not in boxes: boxes[ix]=(g[k].min((0,1)),g[k].max((0,1)))
        lo,hi=boxes[(id(A),i)];u,v=boxes[(id(B),j)]
        if np.any(hi<u) or np.any(v<lo):return False
        for g,k in qq:
            ix=(id(g),k)
            if ix not in trees:trees[ix]=tree(g[k])
        return bool(trees[(id(A),i)].overlap(trees[(id(B),j)]))
    for n,orig in extra.items():
        for k in [281,284,287,375,378,382,328,348,368,371,294,322,332,352,455,458,464,467]:
            if n!=k and overlap(extra,n,full,k):bad.setdefault(f"{n}:stock{k}",[]).append(sample)
    for beam,rail,tip in [(409,413,461),(429,433,470)]:
        for i,j in [(281,beam)]:
            if overlap(extra,i,extra,j):bad.setdefault(f"{i}:new{j}",[]).append(sample)
        for i,j in [(281,beam),(281,rail),(281,tip),(beam,tip),(beam,rail)]:
            if overlap(extra,i,full,j):bad.setdefault(f"{i}:stock{j}",[]).append(sample)
summary={k:dict(count=len(v),first=v[0],last=v[-1]) for k,v in bad.items()}
(out/"sweep.json").write_text(json.dumps(dict(samples=161,scope="upper joint, folded lower stair and drawer rails",intersections=summary),indent=2))
print(summary,flush=True)
assert not summary, summary
