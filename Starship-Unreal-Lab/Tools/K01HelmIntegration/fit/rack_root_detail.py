"""Identify the disconnected castings of the joined rack mesh at the retained forward bulkhead."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from door_glass_clearance import EVIDENCE, SOURCE, bounds, candidate_triangles, emit, intersection, native_triangles, tree


def main():
    id_="part_02287"
    rows=json.loads((SOURCE/"import-manifest.json").read_bytes())["parts"]
    stock=native_triangles([r for r in rows if r["id"]==id_])[id_]
    pair_bvh=tree(stock)
    ob,ts=next((o,ts) for o,ts in candidate_triangles() if o["object"]=="Reference rack, pedal shaft and side stations")
    xyz,ix=np.unique(ts.reshape(-1,3).round(4),axis=0,return_inverse=True)
    inds=ix.reshape(-1,3)
    roots=list(range(len(xyz)))
    def root(i):
        while roots[i]!=i:
            roots[i]=roots[roots[i]]
            i=roots[i]
        return i
    for a,b,c in inds:
        roots[root(b)]=root(a)
        roots[root(c)]=root(a)
    labels=np.asarray([root(row[0]) for row in inds])
    names=np.concatenate([np.repeat(name,n) for name,_,n in ob["primitiveRanges"]])
    groups={}
    for i,j in tree(ts).overlap(pair_bvh):
        cuts=intersection(ts[i],stock[j])
        if cuts:
            groups.setdefault(labels[i],[]).append((i,np.asarray(cuts)))
    records=[]
    for component, hits in groups.items():
        pts=ts[labels==component]; lower,upper=bounds(pts)
        xyz_=np.concatenate([p for _,p in hits])
        max_insert=xyz_.max(0)[0]-887.5
        row={"boundsCm":[lower.round(3).tolist(),upper.round(3).tolist()],"triangles":len(pts),
             "materials":sorted(set(names[labels==component].tolist())),
             "contactMaterials":sorted(set(names[i] for i,_ in hits)),
             "crossingBoundsCm":bounds(xyz_).round(3).tolist(),"forwardTipPastWallCm":round(float(upper[0]-887.5),3)}
        records.append(row)
    emit("rack-root-detail.json",{"wall":id_,"plane":887.5,"components":records})
    print(json.dumps(records,ensure_ascii=False))


if __name__=="__main__":main()
