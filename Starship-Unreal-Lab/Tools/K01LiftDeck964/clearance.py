"""Compare the installed deck, saddle and pin triangles to native moving gate/floor poses."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01LiftDeck963 import inspect_sweep as geom
from mathutils.bvhtree import BVHTree

evidence=geom.ev
out=evidence/"K01LiftDeck964"
read=lambda p:json.loads(Path(p).read_bytes())


def run():
    forecast="--forecast" in sys.argv
    trial=next((float(x.split("=")[1]) for x in sys.argv if x.startswith("--drop=")),None)
    guide=next((float(x.split("=")[1]) for x in sys.argv if x.startswith("--guide=")),0.)
    phase=read(sys.argv[sys.argv.index("--")+1])
    sweep=next(x for x in phase["presentationMetrics"]["checks382"] if "saddleSweepSamples" in x)
    root=np.array([0.,644.,-163.5])
    bodies={}
    for idx,folder in [(494,"K01LiftDeck962"),(534,"K01LiftDeck963"),(540,"K01LiftDeck963"),
                       (537,"K01Mast955"),(543,"K01Mast955")]:
        directory=evidence/folder/"model"
        key=f"batch_{'003' if idx==543 else '002'}_part_{idx:05d}"
        r=read(directory/"manifest.json")["parts"][key]
        path=directory/r["fbx"]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r["sha256"]
        t=geom.tri(geom.io.source.batch_models(path,{key})[key])+r["pivotCm"]-root
        bodies[idx]=(geom.tree(t),t.min(axis=(0,1)),t.max(axis=(0,1)))
    wanted={f"part_{n:05d}" for n in [547,550,553,556,560,563,566,569,572,575,690,693,695,702,703,707,710,719,735]}
    wanted.update(f"contact_{n:04d}" for n in [79,80,81,82,125,127,129,131])
    poses=defaultdict(list)
    for p in sweep["nearby"]:
        if p["asset"][10:] in wanted and abs(p["pose"])<=1:poses[p["asset"]].append(p)
    assert any(k.endswith("part_00735") for k in poses) and any(k.endswith("contact_0131") for k in poses)
    batches=defaultdict(set)
    for k in poses:batches[k[:9]].add(k[10:])
    sources={}
    for batch,ids in batches.items():
        raws=geom.io.source.batch_models(geom.lab/"SourceData/FBX"/(batch+".fbx"),ids)
        for name,raw in raws.items():sources[batch+"_"+name]=geom.tri(raw)
    gaps={};contacts=defaultdict(list);stopmin={}
    for key,xx in poses.items():
        raw=sources[key]
        points,faces=np.unique(raw.reshape(-1,3),axis=0,return_inverse=True)
        faces=faces.reshape(-1,3).tolist()
        for p in xx:
            m=np.asarray(p["matrix"]).reshape(4,3)
            if trial is not None:
                progress=np.clip((abs(p["pose"])-.1)/.9,0,1)
                frac=np.clip((progress-.69)/.07,0,1)
                m[0,2]+=(trial-12)*(1-frac*frac*(3-2*frac))
                if key[10:] in {f"part_{n:05d}" for n in range(547,576)} or key[10:] in {f"contact_{n:04d}" for n in range(79,83)}:
                    m[0,2]+=guide*(1-np.clip((progress-.93)/.07,0,1))
            if forecast:
                progress=np.clip((abs(p["pose"])-.1)/.9,0,1)
                frac=np.clip((progress-.69)/.07,0,1)
                m[0,2]+=12*(1-frac*frac*(3-2*frac))
                if not key.endswith(("00735","0131")):m[:,0]*=1.04
            verts=points@m[1:]+m[0]
            lo=verts.min(0);hi=verts.max(0)
            obstacle=None
            for idx,(tree,minpt,maxpt) in bodies.items():
                sep=np.maximum(lo-maxpt,minpt-hi)
                if max(sep[:2])<0 and abs(p["pose"])<.76:
                    pair=f"{idx}/{key}"
                    if key.endswith(("00735","0131")):
                        gaps[pair]=min(gaps.get(pair,1e9),float(lo[2]-maxpt[2]))
                    if key.endswith(("00560","00563","00566","00569","00572","00575")):
                        stopmin[pair]=min(stopmin.get(pair,1e9),float(lo[2]-maxpt[2]))
                if sep.max()>0:continue
                if obstacle is None:obstacle=BVHTree.FromPolygons(verts.tolist(),faces,all_triangles=True)
                if tree.overlap(obstacle):contacts[f"{idx}/{key}"].append(round(p["pose"],5))
    result=dict(clientPoses=sweep["saddleSweepSamples"],uniqueTransforms={k:len(v) for k,v in poses.items()},
                movingMeshes=list(bodies),floorUnderfaceMarginCm=gaps,foldedGuideConservativeZCm=stopmin,
                triangleIntersections={k:[len(v),min(v),max(v)] for k,v in contacts.items()})
    if trial is not None:
        print("trial",trial,guide,result["triangleIntersections"],flush=True)
        return
    (out/("forecast.json" if forecast else "clearance.json")).write_text(json.dumps(result,indent=2))
    print(result["triangleIntersections"],gaps,flush=True)
    assert not contacts, "Actual stow interference remains"
    assert min(gaps.values())>0

if __name__=="__main__":run()
