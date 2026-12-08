"""Compare the real FBX guard frames through the linked end/side folding stroke."""
from pathlib import Path
import sys
import json
import numpy as np
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01Mast955"
group=json.loads((out/"guards/manifest.json").read_bytes())["parts"]
deck_row=group.pop("batch_002_part_00494")
nums=[int(k[-5:]) for k in group]
original=io.source.batch_models(lab/"SourceData/FBX/batch_002.fbx",{f"part_{n:05d}" for n in nums})
fixed={}
old={}
def mesh(raw,n):
    v=raw["V"]*[100,-100,100]+io.ORIGINS[f"part_{n:05d}"]
    return v,raw["corners"][io.source.triangles(raw)].tolist()
for k,r in group.items():
    n=int(k[-5:])
    fixed[n]=mesh(io.source.batch_models(out/"guards"/r["fbx"],{k})[k],n)
    old[n]=mesh(original[f"part_{n:05d}"],n)
pairs=[(a,b) for a in [505,508,511,515,518,521] for b in [525,528,531]]
deck_name="batch_002_part_00494"
deck_raw=io.source.batch_models(out/"guards"/deck_row["fbx"],{deck_name})[deck_name]
dv,di=mesh(deck_raw,494)
labels=np.repeat(deck_raw["mat"],deck_raw["sizes"]-2)
base=io.source.batch_models(lab/"SourceData/FBX/batch_002.fbx",{"part_00494"})["part_00494"]
base_v,base_i=mesh(base,494)
def triangle_keys(tris):
    return sorted(tuple(sorted(tuple(p) for p in t.round(3))) for t in tris)
assert triangle_keys(dv[np.array(di)[labels==0]])==triangle_keys(base_v[np.array(base_i)])
cheeks=np.array(di)[labels==1]
seats=BVHTree.FromPolygons(dv.tolist(),cheeks.tolist(),all_triangles=True)
seat_hits={}
new_conflicts={}; hits_old=0; hits_new=0
remaining={}
for deg in np.linspace(0,90,181):
    def occupied(parts):
        trees={};boxes={}
        co,si=np.cos(np.radians(deg)),np.sin(np.radians(deg))
        for n,(v,ix) in parts.items():
            if n>=525:
                p=np.array((0,715,-151.5))
                mat=np.array(((1,0,0),(0,co,-si),(0,si,co)))
            else:
                s=1 if n<515 else -1
                p=np.array((s*92,645,-159.5))
                mat=np.array(((co,0,-s*si),(0,1,0),(s*si,0,co)))
            q=(v-p)@mat.T+p
            boxes[n]=(q.min(0),q.max(0))
            trees[n]=BVHTree.FromPolygons(q.tolist(),ix,all_triangles=True)
            if parts is fixed and trees[n].overlap(seats):
                seat_hits.setdefault(str(n),[]).append(deg)
        result=set()
        for a,b in pairs:
            l,h=boxes[a];m,x=boxes[b]
            if np.all(h>=m) and np.all(x>=l) and trees[a].overlap(trees[b]):result.add((a,b))
        return result
    before=occupied(old);after=occupied(fixed)
    hits_old+=len(before);hits_new+=len(after)
    for a,b in after:remaining.setdefault(str((a,b)),[]).append(deg)
    for a,b in (after-before):new_conflicts.setdefault(str((a,b)),[]).append(deg)
print("Across 181 poses: existing pair/pose intersections",hits_old,"now",remaining,"seat hits",seat_hits)
assert not new_conflicts and not remaining and not seat_hits
(out/"guard-fold.json").write_text(json.dumps(dict(samples=181,incrementDegrees=.5,checkedPairs=pairs,
    originalPairPoseIntersections=hits_old,replacementPairPoseIntersections=hits_new,
    fixedCheekAndFootContacts=seat_hits,remaining=remaining,newPairPoses=new_conflicts),indent=2))
