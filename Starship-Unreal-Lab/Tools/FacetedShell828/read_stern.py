"""Read the finished binary and compare the original and candidate main-shell projections."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01FacetedShell828/stern"
receipt=json.loads((OUT/"geometry.json").read_text())
src=Path(receipt["basePath"])
sys.path.insert(0,str(src.parents[1]/"source"))
import k1_fbx as reader


def perimeter(faces):
    count=Counter(tuple(sorted((int(i),int(j)))) for a,b,c in faces for i,j in ((a,b),(b,c),(c,a)))
    return {i for i,n in count.items() if n==1},max(count.values())


def render(mesh,origin,angles,pivot):
    fov=64
    pitch,yaw=np.deg2rad(angles)
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0.])
    axes=np.stack((forward,right,np.cross(forward,right)))
    v=mesh["V"]*np.array([100,-100,100])+pivot
    view=(v-origin)@axes.T
    xy=view[:,1:]/view[:,:1]*[960/np.tan(np.deg2rad(fov/2)),-960/np.tan(np.deg2rad(fov/2))]+[960,540]
    zbuf=np.full((1080,1920),-np.inf)
    visible=np.full((1080,1920),-1)
    for n,indices in enumerate(mesh["corners"].reshape(-1,3)):
        pos=v[indices]
        if np.dot(np.cross(pos[1]-pos[0],pos[2]-pos[0]),origin-pos[0])>=0: continue
        coords=xy[indices]
        x,y=np.maximum([0,0],np.floor(coords.min(0)).astype(int))
        X,Y=np.minimum([1920,1080],np.ceil(coords.max(0)).astype(int))
        if X<=x or Y<=y:continue
        a,b,c=coords; e,f=b-a,c-a
        det=e[0]*f[1]-e[1]*f[0]
        if abs(det)<1e-9:continue
        h,w=np.ogrid[y:Y,x:X]
        u=((w+.5-a[0])*f[1]-(h+.5-a[1])*f[0])/det
        s=(e[0]*(h+.5-a[1])-e[1]*(w+.5-a[0]))/det
        z=(1-u-s)/view[indices[0],0]+u/view[indices[1],0]+s/view[indices[2],0]
        hit=(u>=0)&(s>=0)&(u+s<=1)&(z>zbuf[y:Y,x:X])
        zbuf[y:Y,x:X][hit]=z[hit]
        visible[y:Y,x:X][hit]=n
    return visible


def run():
    row=receipt["parts"]["part_02484"]
    base,new=[reader.batch_models(p)["part_02484"] for p in (src,OUT/row["fbx"])]
    original=base["mat"]==5
    count=len(original)
    bfaces=base["corners"].reshape(-1,3)
    nfaces=new["corners"].reshape(-1,3)
    changed=np.r_[original,np.ones(len(nfaces)-len(bfaces),dtype=bool)]
    old_boundary,oldmax=perimeter(bfaces[original])
    new_boundary,newmax=perimeter(nfaces[changed])
    assert old_boundary==new_boundary and newmax==2
    report=dict(originalBoundaryEdges=len(old_boundary),candidateBoundaryEdges=len(new_boundary),
                newUnpairedInsideEdges=len(new_boundary-old_boundary),maxEdgeUse=newmax,cameras={})
    for name,eye,angles in (("shipping-stern-three-quarter",[-3000,2100,1000],[-13.810273,-35.24613]),
                            ("stern-on",[-3300,-16,146.5],[0,0])):
        before=render(base,eye,angles,row["pivot"])
        after=render(new,eye,angles,row["pivot"])
        bm=before>=0;am=after>=0
        old_zone=bm&original[np.maximum(before,0)]
        new_zone=am&changed[np.maximum(after,0)]
        record=dict(silhouetteDifferencePixels=int(np.sum(bm!=am)),
                    oldClosurePixels=int(np.sum(old_zone)),newClosureAndReturnPixels=int(np.sum(new_zone)),
                    frontFacingNewFoldPixels=int(np.sum(after>=count)),holesAtFormerClosurePixels=int(np.sum(old_zone&~am)),
                    fullWidth=1920,fullHeight=1080,eye=eye,pitchYaw=angles)
        assert record["silhouetteDifferencePixels"]==0 and record["holesAtFormerClosurePixels"]==0
        report["cameras"][name]=record
    (OUT/"independent-readback.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report))


if __name__=="__main__":
    run()
