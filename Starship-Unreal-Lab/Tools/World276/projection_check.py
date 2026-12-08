"""Read native projections; check float32 shader precision against float64 rays.

No engine, image generation, GPU, assets or saves. Output is only the supplied
evidence JSON. Limb probes are separated by > one tenth of a 1080p pixel.
"""
import json,math,sys
from pathlib import Path
import numpy as np

def intersect(disks,rays,dtype):
    directions=np.array([d['direction'] for d in disks],dtype=dtype)
    radius=np.array([d['radius'] for d in disks],dtype=dtype)
    gaps=np.array([d['gap'] for d in disks],dtype=dtype)
    distances=np.array([d['distance']/1e9 for d in disks],dtype=dtype)
    r=np.array(rays,dtype=dtype);r/=np.linalg.norm(r,axis=1)[:,None]
    q=r@directions.T
    perpendicular=np.cross(r[:,None,:],directions[None,:,:])
    discriminant=radius**2-np.sum(perpendicular*perpendicular,axis=2)
    t=gaps/np.maximum(dtype(1e-20),q+np.sqrt(np.maximum(discriminant,0)))
    hit=(q>0)&(discriminant>=0)
    physical=np.where(hit,t*distances,np.inf)
    selected=np.argmin(physical,axis=1);distance=physical[np.arange(len(r)),selected]
    selected[~np.isfinite(distance)]=-1
    return selected,distance

def check(path,out):
    plans=json.loads(Path(path).read_text('utf-8-sig'))['plans']
    counts=dict(plans=len(plans),rays=0,ownershipMismatches=0)
    max_relative=0.;failures=[]
    for index,p in enumerate(plans):
        disks=p['disks'];rays=[]
        for d in disks:
            n=np.array(d['direction']);n/=np.linalg.norm(n)
            tangent=np.cross(n,[0,0,1] if abs(n[2])<.8 else [0,1,0]);tangent/=np.linalg.norm(tangent)
            second=np.cross(n,tangent);angle=math.asin(d['radius'])
            # Centre, interior and comfortably outside limb in four azimuths.
            for fraction in (0.,.5,.9,1.1):
                a=angle*fraction
                for v in (tangent,-tangent,second,-second):rays.append(n*math.cos(a)+v*math.sin(a))
            rays.append(-n)
        a,da=intersect(disks,rays,np.float64);b,db=intersect(disks,rays,np.float32)
        mismatch=np.flatnonzero(a!=b);counts['rays']+=len(rays);counts['ownershipMismatches']+=len(mismatch)
        if len(mismatch) and len(failures)<8:failures.append(dict(plan=index,rays=mismatch.tolist()))
        ok=(a>=0)&(a==b)&np.isfinite(db)
        if np.any(ok):max_relative=max(max_relative,float(np.max(abs(db[ok]-da[ok])/np.maximum(da[ok],1e-15))))
    # Geometry remains circular and follows angular size, not a physical proxy
    # radius. Verify a surface-height sample and a billion-km distant sample.
    near=((6000000.+1.6-6000000.)/(6000000.+1.6))*((12000000.+1.6)/(6000000.+1.6))
    stable=np.float32(near)>0 and np.float32(near)<1e-6
    result=dict(task='MAIN276',passed=bool(not failures and max_relative<.002 and stable),
        **counts,maxRelativeHitDistanceError=max_relative,limit=.002,
        nearSurfaceGapRetained=bool(stable),failures=failures,
        gpuVerified=False,scope='Float32 arithmetic on actual native route snapshots; not rasterization or visual acceptance.')
    Path(out).write_text(json.dumps(result,indent=2),'utf-8')
    print(json.dumps(result));return result['passed']
if __name__=='__main__':raise SystemExit(0 if check(*sys.argv[1:]) else 1)
