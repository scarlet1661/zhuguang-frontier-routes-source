"""Intersect the changed steel with nearby original and mounted triangles at the recorded client poses."""
from pathlib import Path
from collections import defaultdict
import hashlib,json,re,sys
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01Mast955 import model as mast
io=mast.io
lab=mast.LAB
ev=mast.OUT.parents[1]
out=ev/"K01LiftDeck963"
read=lambda p:json.loads(p.read_bytes())

def tri(raw):
    return (raw["V"]*[100,-100,100])[raw["corners"][io.source.triangles(raw)]]

def tree(t):
    return BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.shape[0]*3).reshape(-1,3).tolist(),all_triangles=True)

def main():
    info=read(out/"captures.json")
    phase=read(Path(info["after"])/"phase-110.json")
    stats=next(x for x in phase["presentationMetrics"]["checks382"] if "saddleSweepSamples" in x)
    poses=defaultdict(list)
    for p in stats["nearby"]:poses[p["asset"]].append(p)
    live=read(Path(info["overlay"])/"mounted/files.json")
    private={}
    for recipe in [*ev.glob("K01*/assets/*/recipe.json"),*ev.glob("K01*/*/assets/*/recipe.json")]:
        bundle=recipe.parent/"bundle"
        pak=next(bundle.glob("*.pak"),None)
        if pak is None or pak.name not in live or not (bundle/"files.json").is_file():continue
        if any(live.get(k)!=v for k,v in read(bundle/"files.json").items()):continue
        for k,r in read(recipe).get("rows",{}).items():
            if k in poses and "fbx" in r and (k not in private or pak.name>private[k][0]):
                archived=recipe.parent/"input"/(k+".fbx")
                private[k]=(pak.name,archived if archived.is_file() else Path(r["fbx"]),r["sha256"])
    original={}
    batch=defaultdict(set)
    for name in poses:
        m=re.fullmatch(r"(batch_\d+)_(part_\d+|contact_\d+)",name)
        if m and name not in private:batch[m[1]].add(m[2])
    for filename,names in batch.items():
        for key,raw in io.source.batch_models(lab/"SourceData/FBX"/(filename+".fbx"),names).items():
            original[filename+"_"+key]=tri(raw)
    deck=np.array([0,644,-163.5])
    pairs=[]
    for num,side in [(534,1),(540,-1)]:
        k=f"batch_002_part_{num:05d}"
        tw=[]
        for folder in (out/"model",mast.OUT):
            r=read(folder/"manifest.json")["parts"][k]
            triangles=tri(io.source.batch_models(folder/r["fbx"],{k})[k])+r["pivotCm"]-deck
            # Keep faces reaching the reshaped side of the shared cast section.
            triangles=triangles[(triangles[:,:,0]*side).min(1)<115.199]
            tw.append(triangles)
        pairs.append((side,*tw))
    unhandled=[]; summary={}
    for name,xx in poses.items():
        if name in private:
            _,path,sha=private[name]
            assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
            points=tri(io.source.batch_models(path,{name})[name])
        elif name in original:points=original[name]
        else:
            unhandled.append(name);continue
        hits,common=0,0;first=None
        obstacle=tree(points)
        for p in xx:
            mat=np.array(p["matrix"]).reshape(4,3)
            inverse=np.linalg.inv(mat[1:])
            for side,new,old in pairs:
                if tree((new-mat[0])@inverse).overlap(obstacle):
                    hits+=1
                    if tree((old-mat[0])@inverse).overlap(obstacle):common+=1
                    if first is None:first=dict(pose=p["pose"],side=side)
        summary[name]=dict(transforms=len(xx),contactSamples=hits,alsoOnBaseline=common,first=first)
    result=dict(poses=stats["saddleSweepSamples"],broadphaseShapes=len(poses),unresolved=unhandled,neighbours=summary)
    (out/"sweep.json").write_text(json.dumps(result,indent=2))
    print("Unresolved:",unhandled,"contact:",{k:v for k,v in summary.items() if v["contactSamples"]},flush=True)

if __name__=="__main__":main()
