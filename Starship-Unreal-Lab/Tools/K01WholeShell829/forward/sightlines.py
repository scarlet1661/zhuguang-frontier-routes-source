"""Check the actual exported delta against sight lines out of all three cockpit panes."""
import json
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from skin import HERE,read,source


def tree(tris):
    verts=np.asarray(tris).reshape(-1,3)
    return BVHTree.FromPolygons(verts.tolist(),np.arange(len(verts)).reshape(-1,3).tolist(),all_triangles=True)


def main():
    stock=read()
    existing=tree(np.concatenate([v for k,v in stock.items() if k>="part_02452" or k=="part_01839"]))
    key="SM_K01_ForwardShell829"
    p=source.batch_models(HERE/(key+".fbx"))[key]
    additions=tree((p["V"]*[100,-100,100])[p["corners"][source.triangles(p)]])
    eye=Vector((725,0,187))
    report={"eyeUEcm":list(eye),"maximumRayLengthCm":3500,"panes":{}}
    for pane in ("part_01821","part_01822","part_01823"):
        open_rays=0
        obstructed=[]
        samples=set()
        for a,b,c in stock[pane]:
            if np.linalg.norm(np.cross(b-a,c-a))<1:
                continue
            for i in range(1,15):
                for j in range(1,16-i):
                    sample=a+(b-a)*i/16+(c-a)*j/16
                    ck=tuple(sample.round(2))
                    if ck in samples:continue
                    samples.add(ck)
                    direction=(Vector(sample)-eye).normalized()
                    if existing.ray_cast(eye,direction,3500)[0] is not None:
                        continue
                    open_rays+=1
                    contact=additions.ray_cast(eye,direction,3500)[0]
                    if contact is not None:
                        obstructed.append([ck,list(contact)])
        report["panes"][pane]=dict(sampleCount=len(samples),baselineOpen=open_rays,
                                    newlyObstructed=len(obstructed),example=obstructed[:1])
    print(json.dumps(report))
    assert all(pane["baselineOpen"]>0 and pane["newlyObstructed"]==0 for pane in report["panes"].values())
    (HERE/"sightlines.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":main()
