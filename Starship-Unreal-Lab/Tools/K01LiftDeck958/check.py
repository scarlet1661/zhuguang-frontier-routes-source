"""Geometry acceptance on the re-read closed deck in ship coordinates (cm)."""
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01LiftDeck958"
ev=out.parent
def load(folder,n):
    name=f"batch_002_part_{n:05d}"
    raw=io.source.batch_models(folder/(name+".fbx"),{name})[name]
    v=raw["V"]*[100,-100,100]+io.ORIGINS[f"part_{n:05d}"]
    return v[raw["corners"][io.source.triangles(raw)]],np.repeat(raw["mat"],raw["sizes"]-2)
def tree(tris):
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),np.arange(tris.size//3).reshape(-1,3).tolist(),all_triangles=True)
def signature(t):return tuple(sorted(map(tuple,t.round(3))))
stock,s=load(ev/"K01Mast955/guards",494)
seats=Counter(signature(t) for t in stock[s!=0])
tris,_=load(out/"model",494)
body=[]
for t in tris:
    k=signature(t)
    if seats[k]:seats[k]-=1
    else:body.append(t)
assert not +seats
body=np.array(body)
edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for t in body.round(3) for a,b in zip(t,np.roll(t,-1,axis=0)))
print("Edge incidences",Counter(edges.values()))
assert set(edges.values())=={2}
deck=tree(body)
def levels(x,y):
    hit=lambda z,sign:deck.ray_cast((x,y,z),(0,0,sign))[0].z
    return hit(-130,-1),hit(-180,1)
grid=np.array([levels(x,y) for y in np.linspace(564,669,64) for x in np.linspace(-93,93,85)])
th=grid[:,0]-grid[:,1]
assert 9.40<th.min() and th.max()<10.01
side_center=[levels(x,649) for x in [-92,0,92]]
assert np.ptp(np.array(side_center)[:,0])<.06
# 7 cm of horizontal transfer land at the ground entrance, forty-eight centimetres of taper behind it.
tips=np.array([levels(x,y)[0] for x in np.linspace(-71,71,11) for y in (718.01,720,723,725)])
lip=tips+9.05-(-163.5)
assert lip.min()>.20 and lip.max()<.28
ground_clear=body.min((0,1))[2]+9.05+163.5
assert 0.04<ground_clear<.06
# The integral beam is below the old running plane. Only intentional foot seating contacts are shared.
low=body[body[:,:,2].min(1)<-163.6]
added=tree(low)
fold_hits=0
folded=[]
for n in (505,508,511,515,518,521,525,528,531):
    q,_=load(ev/"K01Mast955/guards",n)
    for deg in np.linspace(0,90,181):
        c,s=np.cos(np.radians(deg)),np.sin(np.radians(deg))
        if n>=525:p=[0,715,-151.5];rot=[[1,0,0],[0,c,-s],[0,s,c]]
        else:
            side=1 if n<515 else -1;p=[side*92,645,-159.5];rot=[[c,0,-side*s],[0,1,0],[side*s,0,c]]
        pose=(q-p)@np.array(rot).T+p
        fold_hits+=len(added.overlap(tree(pose)))
        if deg==90:folded.append(pose)
assert not fold_hits,fold_hits
hk="part_02484";r=io.source.batch_models(ev/"K01HullSkin952/model"/(hk+".fbx"),{hk})[hk]
pivot=json.loads((ev/"K01VentBay936/model/manifest.json").read_bytes())["parts"][hk]["pivotCm"]
v=r["V"]*[100,-100,100]+pivot
hull=BVHTree.FromPolygons(v.tolist(),r["corners"][io.source.triangles(r)].tolist(),all_triangles=True)
# Pose(): the platform first aligns across X, then slides in Y, then descends in Z.
hits=[];upper_hits=[]
cluster=np.concatenate([tris,*folded,*[load(ev/"K01Mast955/model",n)[0] for n in (534,540)]])
for off in [*([x,-435.,118.0] for x in np.linspace(-270,0,91)),*([0,y,109.5-8.5*y/435.] for y in np.linspace(-435,0,146)),
            *([0,0,z] for z in np.linspace(109.5,9.05,51))]:
    if hull.overlap(tree(low+off)):hits.append(off)
    if off[1]<0 and hull.overlap(tree(cluster+off)):upper_hits.append(off)
print("Hull crossing count",len(hits),hits[:2])
# Distinguish pre-existing crossings from the added underside where the source hull already encloses the mechanism.
report={"closedBody":True,"floorWebThicknessRangeCm":[float(th.min()),float(th.max())],"sampleCount":len(grid),
        "mainPlaneCrossSection":side_center,"toeGroundHeightRangeCm":[float(lip.min()),float(lip.max())],
        "bottomGroundClearanceCm":float(ground_clear),"guardPoseIntersections":fold_hits,"hullSampleHits":hits,"stowAssemblyHits":upper_hits}
(out/"geometry.json").write_text(json.dumps(report,indent=2))
assert not hits and not upper_hits,(len(hits),len(upper_hits),upper_hits[:1])
print(report)
