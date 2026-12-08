"""Use the re-read FBX, independent of the generator, for the bearing and fold checks."""
from collections import Counter
from pathlib import Path
import json
import sys
import numpy as np
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01LiftDeck957"
old=out.parent/"K01LiftDeck956/model"
guards=out.parent/"K01Mast955/guards"
saddles=out.parent/"K01Mast955/model"
def load(folder,n):
    k=f"batch_002_part_{n:05d}"
    r=io.source.batch_models(folder/(k+".fbx"),{k})[k]
    v=r["V"]*[100,-100,100]+io.ORIGINS[k[-10:]]
    return v[r["corners"][io.source.triangles(r)]],r

def tree(tris):
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),np.arange(len(tris)*3).reshape(-1,3).tolist(),all_triangles=True)

def signature(t):
    return tuple(sorted(tuple(p) for p in t.round(3)))

source,r=load(guards,494)
new,updated=load(out/"model",494)
baseline,_=load(old,494)
slots=np.repeat(r["mat"],r["sizes"]-2)
seats=Counter(signature(t) for t in source[slots!=0])
body=[]
for t in new:
    k=signature(t)
    if seats[k]: seats[k]-=1
    else: body.append(t)
assert not +seats
body=np.array(body)
edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for t in body.round(3) for a,b in zip(t,np.roll(t,-1,axis=0)))
assert all(n==2 for n in edges.values()),Counter(edges.values())
top=-162.5
edge=body[body[:,:,2].max(1)>top+.075]
markings=[load(out/"model",n)[0] for n in (497,500)]
high=np.concatenate([edge,*markings])
added=tree(high)
deck=tree(body)
def thickness(x,y):
    a=deck.ray_cast((x,y,-130),(0,0,-1))[0]
    b=deck.ray_cast((x,y,-180),(0,0,1))[0]
    return a.z-b.z
left,right,back=[thickness(x,y) for x,y in [(-88,601),(88,601),(0,723.5)]]
assert np.allclose([left,right,back],[6.6,6.6,6.0],atol=.02),(left,right,back)
central=lambda a:Counter(signature(t) for t in a[(np.abs(a[:,:,0])<=77.21).all(1)&(a[:,:,1]>=569.49).all(1)&(a[:,:,1]<=718.51).all(1)&(a[:,:,2]>=top-.55).all(1)])
assert central(baseline)==central(new)
fail={}
def check(n,mesh,deg):
    overlaps=added.overlap(tree(mesh))
    if overlaps:
        tris=high[[i for i,j in overlaps]]
        fail.setdefault(n,[]).append((float(deg),len(overlaps),tris.min((0,1)).round(1).tolist(),tris.max((0,1)).round(1).tolist()))
for n in (534,540):
    check(n,load(saddles,n)[0],0)
for n in (505,508,511,515,518,521,525,528,531):
    pts,_=load(guards,n)
    for deg in np.linspace(0,90,181):
        c,s=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
        if n>=525:
            pivot=np.array([0.,715.,-151.5]);rotation=np.array([[1,0,0],[0,c,-s],[0,s,c]])
        else:
            side=1 if n<515 else -1
            pivot=np.array([side*92.,645.,-159.5])
            rotation=np.array([[c,0,-side*s],[0,1,0],[side*s,0,c]])
        check(n,(pts-pivot)@rotation.T+pivot,deg)
lo=body.min((0,1)); hi=body.max((0,1))
print("Fold/seat overlaps", {k:(v[0],v[-1]) for k,v in fail.items()})
assert not fail
assert abs(lo[2]-(-164.5))<.002
# At full stow the freight root has moved -270 X and -435 Y; the platform
# moves from -163.5 to -54 Z. Test the actual selected hull at that end stop.
hull_key="part_02484"
hull_path=out.parent/"K01HullSkin952/model"/(hull_key+".fbx")
hull=io.source.batch_models(hull_path,{hull_key})[hull_key]
pivot=json.loads((out.parent/"K01VentBay936/model/manifest.json").read_bytes())["parts"][hull_key]["pivotCm"]
hv=hull["V"]*[100,-100,100]+pivot
shell=BVHTree.FromPolygons(hv.tolist(),hull["corners"][io.source.triangles(hull)].tolist(),all_triangles=True)
stowed=high+[-270,-435,109.5]
stowed_hits=len(shell.overlap(tree(stowed)))
assert not stowed_hits,stowed_hits
result=dict(deckBodyTriangles=len(body),bearingTriangles=sum(slots!=0).item(),openEdges=0,loadedTreadTrianglesRetained=sum(central(new).values()),
            leftRightOuterBeamCm=[left,right],closedEdgeCm=back,bodyWorldBoundsCm=[lo.tolist(),hi.tolist()],
            halfDegreeFoldPoses=181,guardPieces=9,newVisualIntersections=fail,stowedHullCrossings=stowed_hits,
            minimumZChange=round(float(lo[2]-baseline.min((0,1))[2]),4))
(out/"geometry.json").write_text(json.dumps(result,indent=2))
print(result)
