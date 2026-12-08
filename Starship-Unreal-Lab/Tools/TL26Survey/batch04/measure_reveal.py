"""Measure signed intrusion only over the finite area of each struck reveal triangle."""
import numpy as np
from hinge_contact import native_tri
from scope import ART,B3,G1,OUT,UP,read,write
from drive import mechanism,motion
from measure import transform


def over_face(triangle,face):
    a,b,c=face
    basis=np.stack([b-a,c-a],axis=1)
    xy=(np.linalg.pinv(basis)@(triangle-a).T).T
    poly=[np.r_[p,1-q.sum(),q] for p,q in zip(triangle,xy)]
    for axis in range(3,6):
        new=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            if p[axis]>=0:new.append(p)
            if (p[axis]>=0)!=(q[axis]>=0):
                new.append(p+(q-p)*(p[axis]/(p[axis]-q[axis])))
        poly=new
        if not poly:break
    return [p[:3] for p in poly]


def run():
    by=read(OUT/"native-hinge-contacts.json")["byPart"]
    hull="SM_TL26_Hull_Crew";pair="/"+UP+"/"+hull
    before,after=by["B3"+pair],by["new"+pair]
    signature=lambda rows:[(r["deg"],r["count"]) for r in rows]
    assert signature(before)==signature(after)
    assert not any(k.startswith("new/") and k!="new"+pair for k in by)
    baseline=read(B3/"after/native-geometry.json")
    meshes=read(OUT/"after/native-geometry.json")
    fixed=native_tri(baseline[hull]); upper=native_tri(meshes[UP])
    angles={v:m[UP] for stage,v,m in motion(mechanism()) if stage=="fold"}
    aperture=np.array([790.,-447.63,103.75])
    pieces=set();best={};all_affected=set();zones={}
    for rec in after:
        pieces.update(rec["labels"]);all_affected.update(rec["indices"])
        triangles=transform(upper[rec["indices"]],angles[rec["deg"]])
        for j in rec["otherIndices"]:
            face=fixed[j]
            zone="lintel" if face[:,2].min()>100. else "sill" if face[:,2].max()<50. else "jamb"
            item=zones.setdefault(zone,dict(angles=set(),maxDepthCm=0.))
            item["angles"].add(rec["deg"])
            unit=np.cross(face[1]-face[0],face[2]-face[0])
            unit/=np.linalg.norm(unit)
            if (aperture-face[0])@unit<0:unit=-unit
            for ii,tri in zip(rec["indices"],triangles):
                for q in over_face(tri,face):
                    depth=float((face[0]-q)@unit)
                    if depth>item["maxDepthCm"]:
                        item.update(maxDepthCm=depth,atDegrees=rec["deg"],xyz=q.tolist())
                    if depth>best.get("depthCm",0.):
                        best=dict(depthCm=depth,deg=rec["deg"],rampTri=ii,revealTri=j,
                                  rampPoint=q.tolist(),onReveal=(q+unit*depth).tolist())
    assert best and pieces.isdisjoint(set(read(ART/G1/"data/replacement.json")["replace"][0]["newPieces"]))
    combined=read(OUT/"ramp-sweep.json")
    old_low_count=sum(r["count"] for k,rows in by.items() if k.startswith("B3/SM_TL26_BoardingRampLower/") for r in rows)
    for item in zones.values():item["angles"]=sorted(item["angles"])
    result=dict(addedCrossings=0,upperB3Count=sum(r["count"] for r in before),upperCandidateCount=sum(r["count"] for r in after),
                lowerB3Count=old_low_count,lowerCandidateCount=0,
                crossingAnglesDeg=[min(angles for angles,_ in signature(after)),max(angles for angles,_ in signature(after))],
                numberOfAffectedAngles=len(after),retainedRampSurfaces=sorted(pieces),
                rampTriangles=sorted(all_affected),counterpart=hull+"/reveal_boarding_door",
                sameUpperCountAtEveryAngle=True,worstProjectedRecess=best,openingZones=zones)
    assert result["upperCandidateCount"]==combined["phases"]["fold"]["crossingsWithShip"]
    write(OUT/"reveal-clearance.json",result)
    print(result,flush=True)


if __name__=="__main__":
    run()
