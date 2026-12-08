"""Check exported motion envelopes, transferred pivots and upper-post/fixed-fork clearance."""
from pathlib import Path
import json
import sys
from math import pi,sin,cos
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from K01Access954 import model as design
io=design.io
ev=LAB/"Automation/Evidence"
out=ev/"K01Access954"
old=ev/"K01Access953/model"
rows=json.loads((out/"model/manifest.json").read_bytes())["parts"]

def triangles(m,pivot):
    return (m["V"]*[100,-100,100]+pivot)[m["corners"][io.source.triangles(m)]]

def actual(folder,key,pivot):
    return triangles(io.source.batch_models(folder/(key+".fbx"),{key})[key],pivot)

def signature(tri):
    return tuple(sorted(tuple(v) for v in tri.round(3)))

stock={}
for batch in ("batch_002","batch_003"):
    keys={k[-10:] for k in rows if k.startswith(batch)}
    stock.update(io.source.batch_models(LAB/"SourceData/FBX"/(batch+".fbx"),keys))
evidence={};posts={}
journal_counts={}
for asset,row in rows.items():
    key=asset[-10:]; n=int(key[-5:]); kind=row["family"]
    pivot=io.ORIGINS[key]
    verts=np.unique((stock[key]["V"]*[100,-100,100]).round(5),axis=0)
    basis,half=design.frame(verts,kind)
    geometry=actual(out/"model",asset,pivot)
    if n in (409,429):
        original=actual(old,asset,pivot)
        # The stock box is 12 triangles. The rest are the previously approved journal.
        corners={tuple(v) for v in (verts+pivot).round(3)}
        journals={signature(t) for t in original if not all(tuple(v) in corners for v in t.round(3))}
        mask=np.array([signature(t) in journals for t in geometry])
        assert mask.sum()==len(journals)==len(original)-12
        journal_counts[key]=int(mask.sum())
        geometry=geometry[~mask]
    delta=np.abs((geometry-pivot)@basis.T)-half
    overshoot=max(float(delta.max()),0)
    assert overshoot<.003,(key,overshoot)
    evidence[key]=round(overshoot,6)
    if n in (413,433):posts[n]=geometry
    if kind=="shoe":
        assert abs(geometry[:,:,2].min()-(pivot[2]-half[0]))<.003
    if kind=="insert":
        assert abs(geometry[:,:,2].max()-(pivot[2]+half[2]))<.003

def tree(tri):
    points=tri.reshape(-1,3)
    return BVHTree.FromPolygons([Vector(v) for v in points],
        [tuple(range(i,i+3)) for i in range(0,len(points),3)],all_triangles=True)

platform=tree(actual(old,"batch_002_part_00281",io.ORIGINS["part_00281"]))
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def rotate(q,angle,x,z):
    r=q.copy()
    dx=q[:,:,0]-x;dz=q[:,:,2]-z
    r[:,:,0]=x+cos(angle)*dx-sin(angle)*dz
    r[:,:,2]=z+sin(angle)*dx+cos(angle)*dz
    return r

hits={n:[] for n in posts}
for step,t in enumerate(np.linspace(0,1,161)):
    swing=smooth(.18,.34,t); guard=smooth(.48,.58,t)
    angle=pi+(pi-.598030921)*swing
    shift=[12*sin(pi*swing),0,-11+11*smooth(.65,1,swing)+2*sin(pi*swing)]
    for n,tri in posts.items():
        folded=rotate(tri,(-pi/2+(.598030921+pi/2)*guard)-.598030921,103.886878,.377066)
        posed=rotate(folded,angle+.598030921,100,0)+shift
        if platform.overlap(tree(posed)):
            hits[n].append(step)
assert not any(hits.values()),hits
report={"stockBoxRereadOvershootCm":evidence,"originalJournalTriangles":journal_counts,
        "upperPostsAgainst953LandingAndFork":{"poses":161,"hits":hits},
        "treadHeightsAndHeelContactHeightsCmTolerance":.003}
(out/"fit.json").write_text(json.dumps(report,indent=2))
print("Exported boxes:",len(evidence),"journals:",journal_counts,"post/fork contacts:",hits)
