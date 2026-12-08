"""Attribute any native flip-stage contacts to both surfaces and to the previous ramp."""
from collections import defaultdict
import numpy as np
from sweep_ramp import ART,B3,G1,LOW,OUT,UP,crossings,mechanism,motion,read,surfaces,transform,write


def native_tri(r):
    return np.ascontiguousarray(np.asarray(r["points"])[np.asarray(r["indices"]).reshape(-1,3)])


def run():
    baseline={k:native_tri(r) for k,r in read(B3/"after/native-geometry.json").items()}
    surfaces.OUT,surfaces.G3=OUT,ART/G1
    moving,labels=surfaces.native_meshes({UP,LOW})
    by_part=defaultdict(list)
    owner=set()
    for stage,angle,mats in motion(mechanism()):
        if stage!="fold":
            break
        for version,group in (("B3",baseline),("new",moving)):
            for part in (UP,LOW):
                t=transform(group[part],mats[part])
                lo,hi=t.min((0,1))-.01,t.max((0,1))+.01
                for k,other in baseline.items():
                    if k in {UP,LOW}:continue
                    inds=np.flatnonzero(((other.max(1)>=lo)&(other.min(1)<=hi)).all(1))
                    if not len(inds):continue
                    q=np.ascontiguousarray(other[inds])
                    if surfaces.distance(t,q)[0]>.0001:continue
                    count=int(crossings(t,q))
                    if not count:continue
                    entry=dict(deg=angle,count=count)
                    if version=="new":
                        # Retain the exact implicated triangles for cross-section measurement.
                        idx=[i for i,tri in enumerate(t) if crossings(np.ascontiguousarray(tri[None]),q)]
                        fixed_idx=[int(inds[j]) for j,tri in enumerate(q) if crossings(t[idx],np.ascontiguousarray(tri[None]))]
                        entry.update(labels=list(map(str,np.unique(labels[part][idx]))),indices=idx,otherIndices=fixed_idx)
                        owner.add(k)
                    by_part[version+"/"+part+"/"+k].append(entry)
    if owner:
        _,fixed_labels=surfaces.native_meshes(owner)
        for key,poses in by_part.items():
            if not key.startswith("new/"):continue
            other=key.split("/")[-1]
            for row in poses:row["otherFaces"]=list(map(str,np.unique(fixed_labels[other][row["otherIndices"]])))
    write(OUT/"native-hinge-contacts.json",dict(byPart=by_part))
    for k,rows in by_part.items():
        print(k,len(rows),"angles",rows[0]["deg"],rows[-1]["deg"],"count",sum(p["count"] for p in rows),
              "example",rows[len(rows)//2],flush=True)


if __name__=="__main__":
    run()
