"""Prove that the fresh deck FBX closes inside the original swept solid and keeps its bearing seats."""
import json
from collections import Counter
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01LiftDeck956"
base=out.parent/"K01Mast955/guards"
key="batch_002_part_00494"

def load(folder):
    r=io.source.batch_models(folder/(key+".fbx"),{key})[key]
    tri=io.source.triangles(r)
    vertices=r["V"][r["corners"][tri]]*[100,-100,100]
    slots=np.repeat(r["mat"],r["sizes"]-2)
    return r,vertices,slots


def signatures(tris,slots):
    return [(int(s),tuple(sorted(tuple(p) for p in t.round(3)))) for t,s in zip(tris,slots)]

r0,old,s0=load(base)
r1,new,s1=load(out/"model")
assert r1["slots"]==r0["slots"] and list(r1["UV"])==list(r0["UV"])
seats=Counter(sig for sig in signatures(old,s0) if sig[0]!=0)
match=Counter()
body=[]
for tri,sig in zip(new,signatures(new,s1)):
    if match[sig]<seats[sig]:match[sig]+=1
    else:body.append(tri)
assert match==seats and sum(match.values())==1608
body=np.array(body)
flat=body.reshape(-1,3)
lo,hi=flat.min(0),flat.max(0)
assert np.allclose(lo,[-95,-82,-1],atol=.001) and np.allclose(hi,[95,82,1],atol=.001)
edges=Counter()
for tri in body.round(3):
    for a,b in zip(tri,np.roll(tri,-1,axis=0)):
        edges[tuple(sorted((tuple(a),tuple(b))))]+=1
leaks=sum(n!=2 for n in edges.values())
assert not leaks,leaks
tree=BVHTree.FromPolygons(flat.tolist(),np.arange(len(flat)).reshape(-1,3).tolist(),all_triangles=True)
min_thickness=2
samples=0
for x in np.linspace(-93.82,93.82,93):
    for y in np.linspace(-80.82,80.82,81):
        # The four corners are clipped. Only cast within both of the outer bearing lands.
        if abs(x)+abs(y)>94.52+81.52-2.15:continue
        a=tree.ray_cast((x,y,4),(0,0,-1))[0]
        b=tree.ray_cast((x,y,-4),(0,0,1))[0]
        assert a is not None and b is not None,(x,y,a,b)
        min_thickness=min(min_thickness,a.z-b.z)
        samples+=1
assert min_thickness>.85
evidence=dict(sameSeatTriangles=sum(match.values()),deckTriangles=len(body),deckLocalBoundsCm=[lo.tolist(),hi.tolist()],
              openOrNonManifoldEdges=leaks,thicknessSamples=samples,minSampledThicknessCm=min_thickness)
(out/"geometry.json").write_text(json.dumps(evidence,indent=2))
print(evidence)
