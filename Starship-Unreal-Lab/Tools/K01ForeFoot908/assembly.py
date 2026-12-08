"""Revision of the forward landing shoe, damper head and pressed belly doors (cm)."""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForeFootYoke903 import assembly as base

OUT = base.OUT.parent / HERE.name
CHANGED = ('Box', 'Shoe', 'DoorIn', 'DoorOut')


def rectangle(x, y, hx, hy, cut, z):
    return np.array([(x+a, y+b, z) for a,b in (
        (-hx+cut,-hy),(hx-cut,-hy),(hx,-hy+cut),(hx,hy-cut),
        (hx-cut,hy),(-hx+cut,hy),(-hx,hy-cut),(-hx,-hy+cut))])


def add_casting(groups, key, piece):
    t, m = groups[key]
    groups[key] = np.concatenate([t,piece.tris]), np.r_[m,piece.mat]


def head(groups):
    p = base.Piece()
    # Transverse bored bearing joins the two existing eyes. Its solid neck
    # terminates in the fixed cylinder head, behind the innermost rod position.
    base.tube(p,(0,178.75,0),(0,205.25,0),4.9,3.19,0)
    angle=np.arange(32)*math.tau/32
    rings=[np.column_stack((np.full(32,x),192+r*np.cos(angle),z+h*np.sin(angle)))
           for x,r,h,z in [(3.5,3.,2.2,0),(6.55,3.8,3.8,0),(8.85,4.6,4.6,0),(10.04,4.85,4.85,0)]]
    for l,r in zip(rings,rings[1:]):base.old.band(p,l,r,0)
    p.poly(rings[0][::-1],0);p.poly(rings[-1],0)
    add_casting(groups,'Box',p)


def shoe(groups):
    # Original top perimeter is retained as a shared edge. Replace the
    # planar cap with a cast rim and a recessed floor for the sliding linkage.
    t, m = groups['Shoe']
    top = np.all(np.abs(t[:,:,2]+7.98)<1e-8,axis=1)
    assert top.sum()==6
    groups['Shoe'] = (t[~top],m[~top])
    p = base.Piece()
    # A full-width toe feeds a longitudinal load web at the front ankle cheek.
    # Heel and runner travel leave little depth elsewhere in the folded bay.
    outline=rectangle(0,180,43.10,33.55,5.05,-7.98)
    xs=[-43.1,-41.9,-39.4,-37.4,-34.0,-31.0,-21.,-10.,8.,23.,34.,40.,43.1]
    ys=[146.45,149.,151.,156.,159.,161.2,163.,165.,166.5,169.,176.,187.,199.,208.,211.,213.55]
    from model import inside
    from mathutils import Vector,geometry
    vs=[Vector(v[:2]) for v in outline]
    vs += [Vector((x,y)) for y in ys for x in xs if inside((x,y),outline[:,:2])]
    verts,_,faces,*_=geometry.delaunay_2d_cdt(vs,[(i,(i+1)%8) for i in range(8)],[],0,1e-6)
    def raised(x,y):
        toe=np.interp(x,[-43.1,-41.9,-39.4,-37.4,-34,-31],[0,3.6,5.2,5.,2.6,0])
        toe*=np.interp(y,[146.45,149,151,208,211,213.55],[0,.68,1,1,.65,0])
        spine=np.interp(y,[159,161.2,163,165,166.5,169],[0,1.3,4.75,4.75,2.5,0])
        spine*=np.interp(x,[-43.1,-38,-21,8,23,34,43.1],[0,.75,1,.83,.62,.25,0])
        return max(toe,spine)
    for f in faces:
        pixels=[verts[i] for i in f]
        if inside(np.mean(pixels,axis=0),outline[:,:2]):
            p.poly([(v.x,v.y,-7.98+raised(v.x,v.y)) for v in pixels],2)
    add_casting(groups,'Shoe',p)


def door(sign):
    p=base.Piece()
    band=base.old.band
    # One formed skin around three dished bays. Transitions are material
    # thickness, rolled shoulders and radii, rather than ink lines.
    outer=rectangle(0,19.75,47.7,20.1,.87,-.78)
    inner=rectangle(0,19.75,47.46,19.84,1.0,.42)
    band(p,outer,inner,1)
    # Outside face is flush at the perimeter, with a shallow inset/service skin.
    face=rectangle(0,19.75,44.9,17.62,2.2,-.78)
    pocket=rectangle(0,19.75,44.4,17.14,2.14,-.49)
    band(p,face,outer,1);band(p,pocket,face,2);p.poly(pocket[::-1],1)
    # Triangulate interior flat flange with real openings for the pressed dishes.
    holes=[]
    for x,hw in [(-30,11.6),(0,14.65),(30,11.6)]:
        a=rectangle(x,19.1,hw,13.6,3.75,.42)
        b=rectangle(x,19.1,hw-.72,12.88,3.55,.465)
        c=rectangle(x,19.1,hw-2.2,11.4,3.10,.465)
        d=rectangle(x,19.1,hw-3.14,10.46,2.85,-.27)
        holes.append(a)
        band(p,a,b,1);band(p,b,c,1);band(p,c,d,1);p.poly(d,1)
    from mathutils import Vector, geometry
    loops=[inner,*holes];pts=[];edges=[]
    for loop in loops:
        n=len(pts);pts.extend(Vector(v[:2]) for v in loop)
        edges.extend((n+i,n+(i+1)%len(loop)) for i in range(len(loop)))
    verts,_,faces,*_=geometry.delaunay_2d_cdt(pts,edges,[],0,1.e-6)
    from model import inside
    for f in faces:
        xy=[verts[i] for i in f];c=np.mean(xy,axis=0)
        if inside(c,inner[:,:2]) and not any(inside(c,h[:,:2]) for h in holes):
            p.poly([(v.x,v.y,.42) for v in xy],1)
    # Flush-access skin captive fixings, shallow tapered seats and slotted heads.
    for x in (-39,39):
        for y in (6.3,32.8):
            angle=np.arange(12)*math.tau/12
            rings=[np.column_stack((x+r*np.cos(angle),y+r*np.sin(angle),np.full(12,z)))
                   for r,z in ((.95,-.50),(.76,-.65),(.61,-.69))]
            for a,b in zip(rings,rings[1:]):band(p,b,a,2)
            p.poly(rings[-1][::-1],1)
            key=rectangle(x,y,.41,.095,.055,-.70);p.poly(key[::-1],2)
    t=np.array(p.tris)
    if sign<0:
        t=t[:,::-1].copy();t[:,:,1]*=-1
    return t,np.array(p.mat)


def build():
    g=base.build()
    head(g);shoe(g)
    g['DoorIn']=door(1);g['DoorOut']=door(-1)
    return g


def opening(land, index):
    start, end = ((0.,.335),(.032,.365))[index]
    u=float(np.clip((land-start)/(end-start),0,1))
    w=u-.38*u*(1-u)
    return w**3*(10+w*(-15+6*w))


def motion(land):
    leg=float(np.clip((land-.38)/.62,0,1))
    pose=base.motion(.22+.78*leg)
    for j,(k,side) in enumerate((('DoorIn',1),('DoorOut',-1))):
        a=math.radians(-side*92*opening(land,j));c,s=math.cos(a),math.sin(a)
        pose[k]=(np.array([[1,0,0],[0,c,-s],[0,s,c]]),pose[k][1])
    return pose
