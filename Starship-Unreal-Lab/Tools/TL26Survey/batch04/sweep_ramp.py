"""Check both stages against the re-opened UE meshes, then measure the landing edge."""
import sys
import numpy as np
from scope import ART,B3,G1,HERE,LOW,OUT,UP,read,write
from drive import mechanism,motion
sys.path.insert(0,str(HERE.parent/"batch02"))
import surfaces
from measure import transform
sys.dont_write_bytecode=True
sys.path.append(str(ART/G1/"source"))
from b2_kit import crossings


def run():
    surfaces.OUT,surfaces.G3=OUT,ART/G1
    mesh,labels=surfaces.native_meshes({UP,LOW})
    fixed_data=read(B3/"after/native-geometry.json")
    fixed=np.concatenate([np.asarray(raw["points"])[np.asarray(raw["indices"]).reshape(-1,3)]
                          for name,raw in fixed_data.items() if name not in {UP,LOW}])
    lo,hi=fixed.min(1),fixed.max(1)
    def ship_near(tri):
        # The one-centimetre margin makes this a conservative rejection for the intersection test.
        a,b=tri.min((0,1))-1.,tri.max((0,1))+1.
        return np.ascontiguousarray(fixed[((hi>=a)&(lo<=b)).all(1)])
    def touch(a,b):
        if not len(b):
            return 0
        distance=surfaces.distance(a,b)[0]
        return int(crossings(a,b)) if distance<.0001 else 0
    def surfaces_named(part,prefix):
        a=mesh[part][np.char.startswith(labels[part],prefix)]
        assert len(a),prefix
        return np.ascontiguousarray(a)
    m=mechanism(); states=list(motion(m))
    ground=float(read(OUT/"after/inspection-plan.json")["ground"])
    report={s:dict(poses=0,crossingsBetweenFlights=0,crossingsWithShip=0) for s in ("fold","slide")}
    low_ground=float("inf"); closest=float("inf")
    # While the door swings, the two flights have a constant relative pose.
    stowed=touch(mesh[UP],mesh[LOW])
    mid=np.asarray(m["tMid"][UP])
    down=transform(mesh[UP],mid)
    for stage,v,mat in states:
        a=transform(mesh[UP],mat[UP]) if stage=="fold" else down
        b=transform(mesh[LOW],mat[LOW])
        r=report[stage]; r["poses"]+=1
        if stage=="fold":
            r["crossingsBetweenFlights"]+=stowed
            both=np.ascontiguousarray(np.concatenate([a,b]))
            r["crossingsWithShip"]+=touch(both,ship_near(both))
        else:
            distance,_,_=surfaces.distance(b,a)
            closest=min(closest,distance)
            if distance<.0001:r["crossingsBetweenFlights"]+=int(crossings(b,a))
            r["crossingsWithShip"]+=touch(b,ship_near(b))
        low_ground=min(low_ground,float(b[:,:,2].min()-ground))
    model=states[-1][2]
    # Project native rail/flange vertices onto their common travel axis.
    direction=(model[LOW][:3,3]-mid[:3,3])/m["extendCm"]
    direction/=np.linalg.norm(direction)
    lip=transform(surfaces_named(UP,"side_lip"),mid).reshape(-1,3)@direction
    rail=transform(surfaces_named(LOW,"lower_rail"),model[LOW]).reshape(-1,3)@direction
    engaged=min(lip.max(),rail.max())-max(lip.min(),rail.min())
    shoe=transform(surfaces_named(LOW,"lower_wear_shoe"),model[LOW]).reshape(-1,3)
    full_end=transform(mesh[LOW],model[LOW]).reshape(-1,3)
    z=float(full_end[:,2].min())
    contact=full_end[full_end[:,2]<z+.001]
    shoe_contact=shoe[shoe[:,2]<z+.001]
    assert len(shoe_contact)
    old=next(x for x in read(ART/"staging-p0/data/mechanisms.json")["mechanisms"] if x["id"]=="boarding_ramp")
    old_matrix=np.asarray(old["partTransforms"][LOW]["t1"])
    b3=fixed_data[LOW]
    base_points=np.array(b3["points"])[np.array(b3["indices"]).reshape(-1,3)]
    def above_ground(tri,mat):
        return float(transform(tri,mat)[:,:,2].min()-ground)
    r=dict(source="reopened Unreal LOD0 buffers",foldDegrees=m["angleDeg"],travelCm=m["extendCm"],
           slopeDegrees=float(np.rad2deg(np.arctan2(-direction[2],-direction[1]))),
           groundZCm=ground,phases=report,steps={"foldDegrees":1.,"slideCm":.5},
           closestBetweenFlightsCm=closest,fullRailUnderLipCm=float(engaged),
           touchEdgeX=[float(contact[:,0].min()),float(contact[:,0].max())],touchY=float(contact[:,1].mean()),
           wearShoeEdgeX=[float(shoe_contact[:,0].min()),float(shoe_contact[:,0].max())],
           fullAssemblyZeroCrossings=all(v["crossingsBetweenFlights"]==v["crossingsWithShip"]==0 for v in report.values()),
           endGapCm=z-ground,minGroundGapInSweepCm=low_ground,
           baselineB3GapCm=above_ground(base_points,old_matrix),rebuiltAtOldTravelGapCm=above_ground(mesh[LOW],old_matrix))
    write(OUT/"ramp-sweep.json",r)
    print(r,flush=True)
    assert .17<closest<.21 and 40.8<engaged<41.2
    assert 0<=low_ground<=z-ground+.001 and abs((z-ground)-.02)<.006
    assert abs(r["slopeDegrees"]-38)<.01 and np.allclose(r["touchEdgeX"],[744,836],atol=.01)
    assert r["fullAssemblyZeroCrossings"],report


if __name__=="__main__":
    run()
