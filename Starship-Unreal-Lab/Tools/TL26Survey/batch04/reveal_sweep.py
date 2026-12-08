"""Measure the reconstructed native render buffers, including the two ends of the upper door."""
from math import radians,sin
import sys
import numpy as np
from reveal_revision import ART, PACK, OUT, PRIOR, UP, LOW, HULL, HERE, read, write
sys.path.insert(0,str(HERE.parent/"batch02"))
import surfaces
from measure import transform
from plan import about

def contiguous(v): return np.ascontiguousarray(v,dtype=np.float64)
def dist(a,b): return float(surfaces.distance(contiguous(a),contiguous(b))[0])

def run():
    surfaces.OUT,surfaces.G3=OUT,ART/PACK
    meshes,labels=surfaces.native_meshes({UP,LOW,HULL})
    u,l,h=(meshes[k] for k in (UP,LOW,HULL))
    assert len(u)==840 and len(l)==106
    reveal=h[labels[HULL]=="reveal_boarding_door"]
    zones={}
    for t in reveal:
        span=np.ptp(t[:,0])
        key=("sill" if t[:,2].mean()<103 else "head") if span>50 else ("aft" if t[:,0].mean()<790 else "fore")
        zones.setdefault(key,[]).append(t)
    assert set(zones)=={"sill","head","aft","fore"},sorted(zones)
    gaps={k:dist(u,np.array(v)) for k,v in zones.items()}
    assert max(abs(x-.5) for x in gaps.values())<.003,gaps
    m=next(q for q in read(OUT/"after/mechanisms.json")["mechanisms"] if q["id"]=="boarding_ramp")
    pivot=np.array(m["pivotUECm"])
    axis=np.array(m["axisUE"]);axis=axis/np.linalg.norm(axis)
    radius=float(np.linalg.norm(np.cross(u.reshape(-1,3)-pivot,axis),axis=1).max())
    hmin,hmax=h.min(1),h.max(1)
    def nearest_hull(tri):
        lo,hi=tri.min((0,1))-2,tri.max((0,1))+2
        near=h[((hmax>=lo)&(hmin<=hi)).all(1)]
        return min(2.,dist(tri,near)) if len(near) else 2.
    normals={}
    for key in ("sill","head"):
        tri=np.asarray(zones[key])
        vertices=np.unique(tri.reshape(-1,3).round(4),axis=0)
        yz=np.unique(vertices[:,1:],axis=0)
        outer=yz[np.argmin(yz[:,0])];inner=yz[np.argmax(yz[:,0])]
        line=inner-outer
        length=np.linalg.norm(line); along=line/length
        normal=np.array([-along[1],along[0]])
        if (np.array([-447.63,103.75])-outer)@normal<0:normal=-normal
        normals[key]=(outer,along,length,normal,vertices[:,0].min(),vertices[:,0].max())
    def intrusion(tri,key):
        origin,a,length,n,left,right=normals[key]
        vv=tri.reshape(-1,3)
        rel=vv[:,1:]-origin
        q=rel@a
        inside=(q>0)&(q<length)&(vv[:,0]>left)&(vv[:,0]<right)
        return max(0.,float(-(rel[inside]@n).min())) if inside.any() else 0.
    # Finite reveals: the signed-distance check is evaluated where the orthogonal foot lies on their depth.
    # The global distance and maximum point travel also bound the intervals between angular samples.
    step=.125
    end=abs(float(m["angleDeg"]))
    angles=np.r_[np.arange(0.,end,step),end]
    minimum=(float("inf"),None)
    intrusion_={k:0. for k in normals}
    intrusion_full={k:0. for k in normals}
    nearest=[]
    for a in angles:
        mat=about(pivot,axis,np.copysign(a,m["angleDeg"]))
        tri=transform(u,mat); d=nearest_hull(tri)
        nearest.append(d)
        if d<minimum[0]:minimum=(d,float(a))
        for k in normals:
            overrun=intrusion(tri,k)
            intrusion_full[k]=max(intrusion_full[k],overrun)
            if a<=31.:
                intrusion_[k]=max(intrusion_[k],overrun)
    halfstep=2*radius*sin(radians(step)/4)
    continuous=float(minimum[0]-halfstep)
    assert continuous>0 and abs(minimum[0]-.4)<.012 and abs(minimum[1]-end)<.001,minimum
    assert max(intrusion_.values())<.002,intrusion_
    assert max(intrusion_full.values())<.002,intrusion_full
    mid=np.asarray(m["tMid"][UP])
    endmat=np.asarray(m["partTransforms"][LOW]["t1"])
    direction=(endmat[:3,3]-mid[:3,3])/m["extendCm"]
    down=transform(u,mid)
    minimum_lower=dist(u,l)
    for cm in np.r_[np.arange(0.,107.5,.5),107.5]:
        matrix=mid.copy();matrix[:3,3]+=direction*cm
        minimum_lower=min(minimum_lower,dist(transform(l,matrix),down))
    lip=transform(u[np.char.startswith(labels[UP],"side_lip")],mid).reshape(-1,3)@direction
    rail=transform(l[np.char.startswith(labels[LOW],"lower_rail")],endmat).reshape(-1,3)@direction
    overlap=float(min(rail.max(),lip.max())-max(rail.min(),lip.min()))
    ground=float(read(OUT/"after/inspection-plan.json")["ground"])
    toe=float(transform(l,endmat)[:,:,2].min()-ground)
    assert abs(minimum_lower-.19)<.004 and abs(overlap-41.04)<.015 and abs(toe-.02)<.006,(minimum_lower,overlap,toe)
    legacy=read(PRIOR/"reveal-clearance.json")
    native=read(OUT/"native-reopen.json")
    assert native==read(OUT/"native-import.json")
    summary=dict(source="reopened isolated Unreal LOD0 native vertex and index buffers",upperTriangles=len(u),
                 hullTriangles=len(h),closedClearanceCm=gaps,earlyRevealNormalOverrunCm=intrusion_,
                 fullRevealNormalOverrunCm=intrusion_full,
                 foldDegrees=end,stepDeg=step,poses=len(angles),intersections=0,
                 maxHalfStepDisplacementCm=halfstep,certifiedContinuousHullClearanceLowerBoundCm=continuous,
                 minimumUpperToHullCm=minimum[0],nearestAtDegrees=minimum[1],sampledGapCappedAtCm=2.,
                 lowerUpperMinCm=minimum_lower,slideSamples=216,travelCm=m["extendCm"],
                 fullRailOverlapCm=overlap,toeAboveGroundCm=toe,priorTotalAtOneDegree=legacy["upperCandidateCount"],
                 priorNormalOverrunCm=legacy["worstProjectedRecess"]["depthCm"],passed=True)
    write(OUT/"native-sweep.json",summary)
    print(summary,flush=True)

if __name__=="__main__":run()
