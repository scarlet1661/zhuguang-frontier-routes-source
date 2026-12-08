"""Right front gear, isolated clay study. Ship-local centimetres."""
from pathlib import Path
import itertools
import json
import math
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForePlate909 import plate

base = plate.prior.base
bay = base.bay
OUT = plate.OUT.parent / HERE.name
CENTER = 180.
ANKLE = -30.
HEEL = 38.
OUT.mkdir(parents=True, exist_ok=True)


def baseline():
    raw = np.load(plate.prior.OUT / 'author.npz')
    groups = {k: (raw[k], raw[k+'_slots']) for k in base.NAMES}
    for file, keys in [('K01Carrier912/carrier.npz', ('Mount','Carrier')),
                       ('K01AnkleSeat910/plate.npz', ('Shoe',))]:
        extra = np.load(OUT.parent / file)
        for k in keys:
            groups[k] = extra[k], extra[k+'_slots']
    return groups


def shoe():
    # A die-drafted trapezoid in plan, symmetric about the actuator axis.
    p = base.Piece()
    rings = []
    for z,x0,x1,wa,wb in [(-13,-45.9,46,31.8,37.5),(-12,-46.4,46.4,32.2,37.9),
                            (-11.5,-46.4,46.4,32.2,37.9),(-8,-44.9,45.4,31.4,37.1)]:
        cut = 3
        outline = [(x0+cut,-wa),(x1-cut,-wb),(x1,-wb+cut),(x1,wb-cut),
                   (x1-cut,wb),(x0+cut,wa),(x0,wa-cut),(x0,-wa+cut)]
        rings.append(np.array([(x,CENTER+y,z) for x,y in outline]))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        base.old.band(p,a,b,3 if i<2 else 1)
    p.poly(rings[0][::-1],3)
    # Close the upper deck with continuous shoulders beside the machined pockets.
    # Sections terminate on the exact eight vertices of the last perimeter.
    rim=rings[-1]
    xs=np.unique(np.r_[rim[:,0],-38.,-34.,-29.,30.,39.])
    grid=[]
    for x in xs:
        width=np.interp(x,rim[[7,0,1,2],0],CENTER-rim[[7,0,1,2],1])
        ys=np.r_[-width,-13.8,-11.8,-10.,-8.5,-7.,0.,7.,8.5,10.,11.8,13.8,width]
        raised=3.7*np.maximum(0,1-abs(abs(ys)-10.6)/3.4)
        raised*=np.clip((x-rim[:,0].min())/5,0,1)*np.clip((rim[:,0].max()-x)/5,0,1)
        toe=4.45*np.clip((-34-x)/5,0,1)*np.clip((x-rim[:,0].min())/3,0,1)*np.clip((width-abs(ys))/8,0,1)
        grid.append(np.column_stack((np.full(len(ys),x),ys+CENTER,-8+np.maximum(raised,toe))))
    for a,b in zip(grid,grid[1:]):
        for j in range(len(a)-1):p.poly([a[j],b[j],b[j+1],a[j+1]],1)
    for x, cy, half, radius in [(ANKLE,157,8.9,2.72),(ANKLE,203,8.9,2.72),(HEEL,CENTER,5.95,2.21)]:
        rear = x == HEEL
        shape = [(-19 if rear else -11.5,-8.25),(-10,-6.45),(-6,-2.75),(-3.8,2.1),(-2.4,4.0),
                 (.6,4.6),(3.4,3.4),(4.9,1.0),(5.3,-3),(6.1,-8.25)]
        for y in (cy-half,cy+half):
            base.web(p,[(x+dx,z) for dx,z in shape],y,1.5,[(x,radius+.30)],2 if rear else 0)
        base.pin(p,x,0,cy-half-.96,cy+half+.96,radius)
    return np.array(p.tris),np.array(p.mat)


def build():
    src = baseline()
    p = {}
    for key in ('DoorIn','DoorOut'):
        p[key] = src[key]
    p['Shoe'] = shoe()
    for key in ('Mount','Carrier','Box','Fork'):
        t,m = src[key]
        if key == 'Mount':
            use = t[:,:,0].mean(1)<567
            t,m=t[use],m[use]
        if key=='Fork':
            # Drop only the lateral pins for the previous shoe's sliding rocker.
            rocker_pin = ((np.abs(t[:,:,0]+32)<1.5).all(1) & (np.abs(t[:,:,2])<=1.43).all(1))
            t,m=t[~rocker_pin],m[~rocker_pin]
        t=t.copy()
        if key=='Box':
            t[:,:,0]-=19*np.clip((t[:,:,0]-12)/30,0,1)
        if key=='Fork':
            t[:,:,0]+=20*np.clip((-t[:,:,0]-9)/45,0,1)
        t[:,:,1]=157+(t[:,:,1]-192)*.40
        mirror=t[:,::-1].copy()
        mirror[:,:,1]=2*CENTER-mirror[:,:,1]
        p[key]=np.concatenate((t,mirror)),np.tile(m,2)
    for key in ('Mount','RearCarrier','Brace','BraceSlide'):
        t,m=src[key]
        if key=='Mount':
            use=t[:,:,0].mean(1)>567
            t,m=t[use],m[use]
        t=t.copy()
        # Paired clevis eyes in the source are offset by 0.025 cm at most.
        t[:,:,1]=CENTER+(t[:,:,1]-151.85)*.88
        if key=='Brace':
            t[:,:,0]-=6*np.clip((t[:,:,0]-10)/30,0,1)
        if key=='BraceSlide':
            t[:,:,0]+=7*np.clip((-t[:,:,0]-9)/38,0,1)
        if key=='Mount':
            a,b=p[key]
            p[key]=np.concatenate((a,t)),np.r_[b,m]
        else:
            p[key]=t,m
    return p


def motion(land):
    u=base.old.phase(land,.38,1.)
    foot=np.array([562+17*base.old.phase(u,.56,1),-46.6-103.9*u])
    front=np.array([548.,-46.6])
    rear=np.array([586.,-46.6])
    knee=base.turn(front,math.radians(-68)*u,55.)
    knuckle=base.turn(rear,math.pi+math.radians(65)*u+math.radians(35)*base.old.phase(u,.72,1),51.)
    ankle=foot+[ANKLE,0]
    heel=foot+[HEEL,0]
    rot,root=base.frame(knee,ankle)
    tilt,back=base.frame(knuckle,heel)
    def loc(pt):return np.array([pt[0],0,pt[1]])
    p=dict(Mount=(np.eye(3),np.zeros(3)),Carrier=base.frame(front,knee),Box=(rot,root),
           Fork=(rot,loc(ankle)),RearCarrier=base.frame(rear,knuckle),Brace=(tilt,back),
           BraceSlide=(tilt,loc(heel)),Shoe=(np.eye(3),loc(foot)))
    p.update({k:v for k,v in plate.motion(land).items() if k.startswith('Door')})
    return p


def sweep(groups,steps):
    fixed={k:(bay.bounds(t),bay.tree(t)) for k,t in bay.surroundings().items()}
    bad={}
    travel=[]
    pose_errors=[]
    for i in range(steps+1):
        poses=motion(i/steps)
        tris={k:t@poses[k][0].T+poses[k][1] for k,(t,_) in groups.items()}
        objs={k:(bay.bounds(t),bay.tree(t)) for k,t in tris.items()}
        if i==0:
            packed=bay.bounds(np.concatenate([t for k,t in tris.items() if k not in ('Mount','DoorIn','DoorOut')]))
            clearance=[packed[0,2]-max(objs[n][0][1,2] for n in ('DoorIn','DoorOut')),-38.5-packed[1,2]]
        def hit(a,b,target):
            ab,at=objs[a]
            bb,bt=target
            if bay.overlap(ab,bb) and (pairs:=at.overlap(bt)):
                key=a+'/'+b
                first,second=pairs[0]
                bad.setdefault(key,dict(first=i,at=tris[a][first].mean(0).round(2).tolist(),
                                       other=tris[b][second].mean(0).round(2).tolist() if b in tris else []))['last']=i
        for a,b in itertools.combinations(objs,2):hit(a,b,objs[b])
        for a in objs:
            for b,target in fixed.items():
                if (a,b)!=('Mount','part_02484'):hit(a,b,target)
        def axis(k,x):return poses[k][0]@[x,0,0]+poses[k][1]
        pose_errors.extend(np.linalg.norm(axis(a,x)-axis(b,y)) for a,x,b,y in [
            ('Carrier',55,'Box',0),('RearCarrier',51,'Brace',0),('Fork',0,'Shoe',ANKLE),
            ('BraceSlide',0,'Shoe',HEEL)])
        travel.append([np.linalg.norm(axis(a,0)-axis(b,0)) for a,b in [('Box','Fork'),('Brace','BraceSlide')]])
    travel=np.asarray(travel)
    ground=-163.5
    def ground_x(group):
        rot,pos=poses[group]
        return float(pos[0]+(ground-pos[2])*rot[0,0]/rot[2,0])
    result=dict(samples=steps+1,hits=bad,stowedDoorRoofCm=clearance,stowedBoundsCm=packed.tolist(),
                shaftStrokeCm=np.ptp(travel,axis=0).tolist(),
                shaftLengthsCm=[travel.min(0).tolist(),travel.max(0).tolist()],
                minimumEngagementCm=(np.array([42.5+40,47+48.5])-travel.max(0)).tolist(),
                maxJointErrorCm=max(pose_errors),deployedSoleZ=objs['Shoe'][0][0,2],
                deployedFootBounds=objs['Shoe'][0].tolist(),groundContactSpanX=[579-45.9,579+46],
                mainAndControlAxesAtGroundX=[ground_x('Fork'),ground_x('BraceSlide')],
                centerlineY=CENTER,mainStrutAxesY=[157,203],
                deployedMainAngleFromVerticalDeg=float(np.degrees(np.arctan2(abs(poses['Box'][0][0,0]),abs(poses['Box'][0][2,0])))))
    (OUT/'sweep.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
    assert not bad and min(clearance)>0 and max(pose_errors)<1e-6
    assert min(result['minimumEngagementCm'])>0 and abs(result['deployedSoleZ']-ground)<.001
    lo,hi=result['groundContactSpanX']
    assert all(lo<x<hi for x in result['mainAndControlAxesAtGroundX'])


if __name__=='__main__':
    groups=build()
    sweep(groups,int(sys.argv[-1]) if sys.argv[-1].isdigit() else 200)
