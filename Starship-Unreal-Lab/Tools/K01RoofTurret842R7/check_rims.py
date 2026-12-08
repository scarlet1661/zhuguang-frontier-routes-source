"""Measure the exported profiles about the actual shared yaw axis."""
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
T=HERE.parent
sys.path.insert(0,str(T/'K01LowRidgeA1'))
from check_mesh import Roof,k1_fbx


def points(folder,key):
    obj=k1_fbx.batch_models(folder/(key+'.fbx'),{key})[key]
    return np.unique(obj['V']*[100.,-100.,100.],axis=0)


def polygon(xy):
    angles=np.arctan2(xy[:,1],xy[:,0])%(2*np.pi)
    return xy[np.argsort(angles)]


def rim(verts,height):
    keep=np.isclose(verts[:,2],height,atol=.0001,rtol=0)
    return polygon(verts[keep,:2])


def radii(loop,theta):
    # Intersect each radial line with the two actual vertices bracketing it.
    angles=np.arctan2(loop[:,1],loop[:,0])%(2*np.pi)
    hi=np.searchsorted(angles,theta%(2*np.pi))%len(loop)
    a,b=loop[hi-1],loop[hi]
    edge=b-a
    return (a[:,0]*edge[:,1]-a[:,1]*edge[:,0])/(np.cos(theta)*edge[:,1]-np.sin(theta)*edge[:,0])


def measure(folder):
    base=points(folder,'SM_K01Def_base_T2')
    cap=points(folder,'SM_K01Def_yaw')
    lower,upper=rim(base,12.80),rim(cap,3.93)
    theta=np.deg2rad(np.arange(0,360,.10))
    stationary=radii(lower,theta)
    extents=[]
    for yaw in range(360):
        reveal=stationary-radii(upper,theta-np.deg2rad(yaw))
        extents.append((float(reveal.min()),float(reveal.max())))
    return dict(minRimRevealCm=min(row[0] for row in extents),
                maxRimRevealCm=max(row[1] for row in extents),
                atZero=extents[0],atLeft52=extents[-52],atRight52=extents[52])


def main():
    old=measure(T/'K01RoofTurret842R4/model')
    model=HERE/'model'
    new=measure(model)
    assert old['minRimRevealCm']<0 and .77<new['minRimRevealCm']<=new['maxRimRevealCm']<.83
    skin=T/'K01Roof840r1/model'
    key='part_02484'
    part=json.loads((skin/'manifest.json').read_bytes())['parts'][key]
    roof=Roof(k1_fbx.batch_models(skin/part['fbx'],{key})[key],part['pivot'])
    base=points(model,'SM_K01Def_base_T2')
    foot=base[np.isclose(np.linalg.norm(base[:,:2],axis=1),80.85,atol=.0001,rtol=0)]
    foot=foot[np.argsort(np.arctan2(foot[:,1],foot[:,0]))]
    depth=[]
    for fraction in (0,.25,.5,.75):
        for x,y,z in foot+fraction*(np.roll(foot,-1,axis=0)-foot):
            depth.append(roof.hit(x-300,y)-(373.+z))
    # Keep all original contact vertices of the cheeks supported by the new deck.
    arm=points(T/'K01RoofTurret842R6/model','SM_K01Def_arm')
    feet=arm[np.isclose(arm[:,2],arm[:,2].min(),atol=.02)]
    top=points(model,'SM_K01Def_yaw')
    ring=rim(top,6.7)
    ring=ring[np.linalg.norm(ring,axis=1)>78.]
    angle=np.arctan2(feet[:,1],feet[:,0])
    landing=radii(ring,angle)-np.linalg.norm(feet[:,:2],axis=1)
    assert len(foot)>=160 and min(depth)>0 and len(feet)>=3 and min(landing)>1.
    output=dict(previous=old,revised=new,unit='cm',azimuthStepDeg=.1,rotationStepDeg=1,
                minSkirtBurialCm=min(depth),maxSkirtBurialCm=max(depth),
                minArmFootprintMarginCm=float(min(landing)))
    dest=T.parent/'Automation/Evidence'/HERE.name
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'rim-check.json').write_text(json.dumps(output,indent=2),encoding='utf8')
    print(json.dumps(output,indent=1))


if __name__=='__main__':
    main()
