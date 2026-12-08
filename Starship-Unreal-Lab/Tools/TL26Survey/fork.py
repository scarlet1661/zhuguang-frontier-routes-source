"""Continuous no-contact certificate for the three links against the fork during all authored moves."""
import math
from itertools import product
import numpy as np
from common import OUT,read,write
from measure import native_function,source_parts,transform
from plan import PROBE,arm,linkage

def run():
    src=read(OUT/"native-geometry.json")
    meshes={n:np.ascontiguousarray(np.array(v["points"])[np.array(v["indices"]).reshape(-1,3)]) for n,v in src.items()}
    _,labels=source_parts(meshes)
    names=PROBE["movingParts"];turret,*links=names;rest=PROBE["poses"]["stowed"]["angles"]
    frames=linkage(rest);normal=frames[0][:3,1];distance=native_function()
    def pieces(part):
        return {k:np.ascontiguousarray(meshes[part][np.array(labels[part])==k]) for k in sorted(set(labels[part]))}
    fork=pieces(turret);rows=[]
    seq=PROBE["sequence"];done=set()
    for left,right in zip(seq,seq[1:]):
        pair=tuple(sorted((left,right)))
        if pair in done:continue
        done.add(pair)
        a=np.array(PROBE["poses"][left]["angles"],float);b=np.array(PROBE["poses"][right]["angles"],float)
        # The yaw is shared exactly by the fork and all links. Use the rest yaw for every comparison.
        a[0]=b[0]=rest[0]
        for ix,name in enumerate(links,1):
            geom=meshes[name];proj=geom.reshape(-1,3)@normal
            armRadius=np.linalg.norm(geom.reshape(-1,3)-frames[ix][:3,3],axis=1).max()
            radius=np.array([*PROBE["linksCm"][:ix-1],armRadius])
            maximumSpeed=float(np.dot(abs(np.radians(b[1:ix+1]-a[1:ix+1])),radius))
            for piece,obstacle in fork.items():
                fixed=obstacle.reshape(-1,3)@normal
                lateral=max(float(proj.min()-fixed.max()),float(fixed.min()-proj.max()))
                stacks=[(0.,1.)];checked=0;lower=float("inf");touch=None
                if lateral>1e-5:lower=lateral;stacks=[]
                while stacks:
                    lo,hi=stacks.pop();mid=(lo+hi)*.5;checked+=1
                    m=arm(a+(b-a)*mid)[name]
                    d,_,_=distance(transform(geom,m),obstacle)
                    bound=d-maximumSpeed*(hi-lo)*.5
                    if bound>1e-5:lower=min(lower,bound)
                    elif d<1e-6 or hi-lo<1e-7:touch=mid;break
                    else:stacks.extend([(lo,mid),(mid,hi)])
                rows.append(dict(start=left,end=right,part=name,piece=piece,midpoints=checked,certificateCm=lower if math.isfinite(lower) else None,
                                 lateralSeparationCm=lateral,unresolvedAt=touch))
    wrist=[]
    for p,g in pieces(names[2]).items():
        for q,h in pieces(names[3]).items():
            d,i,j=distance(g,h)
            if d<.001:
                joint=frames[3][:3,3]
                wrist.append(dict(fore=p,head=q,stowedTriangleFore=g[i].tolist(),stowedTriangleHead=h[j].tolist(),wristPivot=joint.tolist()))
    write(OUT/"fork-clearance.json",dict(complete=all(r["unresolvedAt"] is None for r in rows),pairs=rows,stowedWristContacts=wrist))
    print("continuous fork checks",len(rows),"stowed wrist contacts",[(v["fore"],v["head"]) for v in wrist],flush=True)
if __name__=="__main__":run()
