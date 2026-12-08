"""A tapered casting around the three MAIN913 foot pivots. Model units are centimetres."""
from pathlib import Path
import json
import sys

import bmesh
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Stance913 import sample as stance
from K01AnkleSeat910 import model as ankle

OUT=stance.OUT.parent/HERE.name
OUT.mkdir(exist_ok=True,parents=True)
base=stance.base
Y=stance.CENTER
Z=-13.
LUGS=[(stance.ANKLE,157.,8.9,2.72),(stance.ANKLE,203.,8.9,2.72),(stance.HEEL,Y,5.95,2.21)]


def folded_survey(groups):
    # Record the lowest surface encountered above each point on the bare contact pad.
    # Symmetrise using the lower of the two sides to keep the casting mirror exact.
    xs=np.arange(-47,48,.5);ys=np.arange(0,39,.5)
    limit=np.full((len(xs),len(ys)),13.)
    for i in range(0,201,2):
        poses=stance.motion(i/200)
        shift=poses['Shoe'][1]
        for name,(geo,_) in groups.items():
            if name in ('Shoe','DoorIn','DoorOut'):continue
            r,p=poses[name]
            tris=geo@r.T+p-shift
            clip=(tris.min(1)[:,2]<0)&(tris.max(1)[:,2]>Z)
            tris=tris[clip]
            if not len(tris):continue
            tree=stance.bay.tree(tris)
            lo,hi=stance.bay.bounds(tris)
            for sign in (-1,1):
                js=np.flatnonzero((Y+sign*ys>=lo[1])&(Y+sign*ys<=hi[1]))
                for j in js:
                    for k in np.flatnonzero((xs>=lo[0])&(xs<=hi[0])):
                        _,_,face,dist=tree.ray_cast((xs[k],Y+sign*ys[j],Z),(0,0,1),13.)
                        if face is not None:limit[k,j]=min(limit[k,j],dist)
    np.savez_compressed(OUT/'envelope.npz',x=xs,y=ys,h=limit)
    print('x rows, abs y columns (cm)',list(range(0,39,2)),flush=True)
    for x in range(-44,46,4):
        print(x,limit[np.argmin(abs(xs-x)),::4].round(1).tolist())


def draft_height(x,dy):
    # Three flat-bottom machined beds. The rounded ends stop inside the toe and heel.
    def pocket(x0,x1,y0,y1,depth,slope):
        distance=np.hypot(max(x0-x,0,x-x1),max(y0-dy,0,dy-y1))
        return depth+slope*distance
    cap=min(11.3,pocket(-32,38,0,8,6.0,1.16),
            pocket(-37,43,13,33.3,6.6,1.65),
            pocket(-21,-7,9.6,12.7,8.60,1.3),
            pocket(-3,37.5,15.2,30.8,4.92,1.40),
            pocket(36,45,13.5,32.5,7.1,1.5))
    # Two open lead-ins feed the three shoe clevises. Keep metal below the cross pins.
    for px,cy,half,r in LUGS:
        radius=np.hypot(max(0,abs(x-px)-2.3),max(0,abs(dy-abs(cy-Y))-half-1.2))
        cap=min(cap,9.55+radius)
    return cap


def outer_half_width(x):
    return np.interp(x,[-46,-43.5,-40,-36,-31,-22,32,43.5,46],
                     [25.5,28.2,30.0,35.0,36.55,36.65,37.45,37.7,35.05])


def casting():
    p=base.Piece()
    # Each row has the same topology. The die face leans in towards a smaller upper
    # perimeter while the dark replaceable contact tread is widest at its shoulder.
    xx=np.unique(np.r_[np.arange(-46.,46.01,1.),-43.5,43.5])
    vv=np.linspace(-1.,1.,91)
    sections=[]
    for shrink_x,shrink_y,height in [(0,.35,0),(-.35,0,.43),(-.35,0,1.65),
                                     (.08,.38,2.0),(.13,.41,2.31),
                                     (2.65,2.30,None),(3.10,2.65,'cap')]:
        x=xx*(46.-shrink_x)/46.
        # Narrow toe / wide heel, short clipped corners and full coverage below both side lugs.
        width=outer_half_width(xx)-shrink_y
        dy=width[:,None]*vv
        xx2=np.broadcast_to(x[:,None],dy.shape)
        if height is None or height=='cap':
            h=np.array([[draft_height(px,abs(yy)) for yy in column] for px,column in zip(x,dy)])
            if height is None:h-=.50
        else:h=np.full_like(dy,height)
        sections.append(np.dstack((xx2,Y+dy,h+Z)))
    def loop(grid):return np.concatenate((grid[:,0],grid[-1,1:],grid[-2::-1,-1],grid[0,-2:0:-1]))
    rings=list(map(loop,sections))
    for k,(a,b) in enumerate(zip(rings,rings[1:])):base.old.band(p,a,b,[3,3,3,2,2,1][k])
    for a,b in zip(rings[0],np.roll(rings[0],-1,axis=0)):p.poly([b,a,[0,Y,Z]],3)
    for a,b in zip(sections[-1],sections[-1][1:]):
        for i in range(len(a)-1):p.poly([a[i],b[i],b[i+1],a[i+1]],0)
    return stance.plate.simplify(p)


def lug(x,y,r):
    # A radiused outer casting smoothly thickens into the floor below the pin.
    span=10.9 if x==stance.ANKLE else 14.5
    poly=[(-span,-9.8),(-span,-6.3),(-8,-4.5),(-6,-2.8),(-4.7,.55),(-4.,2.8),
          (-2.7,4.15),(-1.25,4.85),(.25,5.0),(2.2,4.5),(3.8,3.3),(4.65,1.65),
          (4.9,-1.0),(5.7,-4.3),(6.1,-6.1),(6.1,-9.8)]
    if abs(y-Y)>30:
        poly=[(-5.35+(a+5.35)*.19 if a< -5.35 else a,z) for a,z in poly]
    g=base.Piece()
    bore=r+.30
    # Recess the bore edge by a small chamfer. The bearing remains coaxial with the old pin.
    base.web(g,[(x+a,z) for a,z in poly],y,1.5,[(x,bore)])
    tri=np.asarray(g.tris)
    for t in tri:
        for v in t:
            flare=np.clip((-v[2]-2.45)/6.0,0.,1.)
            v[1]+=np.sign(v[1]-y)*.82*flare**2
            if abs(y-Y)>30:
                # Sink the two outer lug tails into the casting before the narrow toe.
                tail=np.clip((-34.-v[0])/6.0,0.,1.)
                v[1]-=np.sign(y-Y)*flare**2*(1.03+2.55*tail)
    return tri,np.zeros(len(tri),dtype=int)


def verify_change(old_shoe,body,bare,full):
    def measure(tris):
        tree=stance.bay.tree(tris)
        values={}
        for x,y in [(-40,0),(-41,16),(0,35),(32,35),(0,0),(10,23)]:
            pt=tree.ray_cast((x,Y+y,11),(0,0,-1),25)[0]
            values[f'{x},{y}']=None if pt is None else round(pt.z-Z,3)
        return values
    # Two ground widths on the actual contact surface, measured in plan at x +/- 40.
    edge=bare[np.isclose(bare[:,:,2],Z).all(axis=1)]
    wall=stance.bay.tree(bare);assembly=stance.bay.tree(body)
    protrusion=[]
    for x in np.arange(-41.,-22.,.5):
        for z in np.arange(-10.,-5.,.25):
            origin=(x,Y+42.,z)
            a=wall.ray_cast(origin,(0,-1,0),65)[0]
            b=assembly.ray_cast(origin,(0,-1,0),65)[0]
            # At a few heights the ray passes over the side wall and reaches a
            # longitudinal interior rib. Only the visible outer flank is relevant.
            if a is not None and b is not None and a.y>Y+outer_half_width(x)-3.2:
                protrusion.append((round(b.y-a.y,5),float(x),float(z)))
    def sole_width(x):
        yy=[]
        for tri in edge:
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                if min(a[0],b[0])<=x<max(a[0],b[0]):yy.append(a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]))
        return float(max(yy)-min(yy))
    groups=stance.build()
    fixed={k:(stance.bay.bounds(t),stance.bay.tree(t)) for k,t in stance.bay.surroundings().items()}
    bad={}
    for step in range(201):
        poses=stance.motion(step/200)
        s=full+poses['Shoe'][1]
        bounds=stance.bay.bounds(s);tree=stance.bay.tree(s)
        for name,(t,_) in groups.items():
            if name=='Shoe':continue
            rot,pos=poses[name];other=t@rot.T+pos
            if stance.bay.overlap(bounds,stance.bay.bounds(other)):
                pairs=tree.overlap(stance.bay.tree(other))
                if pairs:
                    i,j=pairs[0]
                    bad.setdefault(name,(step,(other[j].mean(0)-poses['Shoe'][1]).round(3).tolist(),
                                         full[i].mean(0).round(3).tolist()))
        for name,(b,target) in fixed.items():
            if stance.bay.overlap(bounds,b) and tree.overlap(target):bad.setdefault(name,(step,'hull'))
        if step==0:
            roof=max(np.max((t@poses[n][0].T+poses[n][1])[:,:,2]) for n,(t,_) in groups.items() if n.startswith('Door'))
            clearance=float(s[:,:,2].min()-roof)
    result=dict(samples=201,unexpectedIntersections=bad,closedDoorClearanceCm=clearance,
                groundZCm=float(full[:,:,2].min()+stance.motion(1)['Shoe'][1][2]),
                widthsAtXMinus40Plus40Cm=[sole_width(-40),sole_width(40)],
                oldThicknessCm=measure(old_shoe),castingThicknessCm=measure(bare),
                maximumBareCastingAndTreadThicknessCm=float(bare[:,:,2].max()-Z),
                outerLugSkirtMaxProjectionCm=max(protrusion),skirtRaySamples=len(protrusion),
                unifiedBodyTriangles=len(body),wholeShoeTriangles=len(full))
    print(json.dumps(result),flush=True)
    (OUT/'geometry.json').write_text(json.dumps(result,indent=2))
    assert not bad and clearance>.64 and abs(result['groundZCm']+163.5)<.001
    assert max(protrusion)[0]<.005


def build():
    ankle.materials=[bpy.data.materials.new(n) for n in ('Cast','Bright','Frame','Tread')]
    bare,ms=casting()
    body=ankle.solid('Tapered casting',bare,ms)
    pins=base.Piece()
    for x,cy,half,r in LUGS:
        for y in (cy-half,cy+half):ankle.fuse(body,ankle.solid('Seat lug',*lug(x,y,r)))
        base.pin(pins,x,0,cy-half-.96,cy+half+.96,r)
    main,slots=ankle.triangles(body)
    # Each detached object should now be a moving pin; all six cheeks are part of one body.
    bm=bmesh.new();bm.from_mesh(body.data)
    todo=[next(iter(bm.verts))]
    seen=set(todo)
    while todo:
        v=todo.pop()
        for e in v.link_edges:
            a=e.other_vert(v)
            if a not in seen:seen.add(a);todo.append(a)
    assert len(seen)==len(bm.verts)
    bm.free()
    pt=np.array(pins.tris);shoe=np.concatenate((main,pt));sm=np.r_[slots,pins.mat]
    old=stance.shoe()[0]
    old_triangles={tri.tobytes() for tri in old.astype(float)}
    assert all(tri.tobytes() in old_triangles for tri in pt.astype(float))
    verify_change(old,main,bare,shoe)
    np.savez_compressed(OUT/'shoe.npz',Shoe=shoe,Shoe_slots=sm,bare=bare)


if __name__=='__main__' and 'survey' in sys.argv:
    folded_survey(stance.build())
elif __name__=='__main__':build()
