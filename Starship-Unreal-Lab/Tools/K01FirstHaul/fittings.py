"""Deterministic Red Falcon shop fixture.
Exact docking-gear/port climbing mechanism transforms from the installed
BayGear and RoofPose. Read the original meshes, one copy per unique part.
No changes to the poses, kinematics, travel or queries in the game.
"""
from dataclasses import replace
from functools import lru_cache
import numpy as np
from rib_loft import Skin,catalog,collect,emit,js,write,put,SITE
from presswork import smooth
def phase(x,lo,hi):return float(smooth((x-lo)/(hi-lo)))
def plane(a,x,y):
    m=np.eye(3)
    m[x,x]=m[y,y]=np.cos(a)
    m[x,y]=-np.sin(a);m[y,x]=np.sin(a)
    return m
def roll(d):return plane(np.radians(d),1,2)
def pitch(r):return plane(r,0,2)
def dir2(r):return np.array([np.cos(r),np.sin(r)])
def heading(a):return np.arctan2(a[1],a[0])
def legs(t):
    for loc,aft in [('F',False),('A',True)]:
        u=phase(t,.38,1.)*(46.9/103.9 if aft else 1.)
        foot=np.array([562.+17.*phase(u,.56,1.),-46.6-103.9*u])
        ankle=foot-[30,0];heel=foot+[38,0]
        p=np.array([548.,-46.6]);q=np.array([586.,-46.6])
        a,b=np.radians([-68*u,180+65*u+35*phase(u,.72,1.)])
        main=p+55.*dir2(a);stay=q+51.*dir2(b)
        e=heading(ankle-main);f=heading(heel-stay)
        for s in [1,-1]:
            offs=np.array([-1363.,160.,-57.]) if aft else np.zeros(3)
            mirror=np.diag([1.,s,1.])
            desc=loc+('S' if s==1 else 'P')
            def pose(key,axis,rotation):
                return desc+key,key,mirror@(offs+axis),mirror@rotation
            if aft:yield pose('AftBayCassette',[0.,0.,0.],np.eye(3))
            for key,(x,z),d in [('Mount',(0.,0.),0.),('Carrier',p,a),('Box',main,e),
                    ('Fork',ankle,e),('RearCarrier',q,b),('Brace',stay,f),
                    ('BraceSlide',heel,f),('Shoe',foot,0.)]:
                yield pose('Box_'+key,[x,0,z],pitch(d))
            for hand,key,lo,hi in [(1,'DoorIn',0.,.335),(-1,'DoorOut',.032,.365)]:
                r=np.clip((t-lo)/(hi-lo),0.,1.)
                v=r-.38*r*(1.-r)
                d=92*v**3*(10.+v*(-15.+6.*v))
                yield pose('Box_'+key,[561.,180.-hand*40.1,-60.72],roll(-hand*d))
def rod(a,b,w):
    v=np.subtract(b,a);length=np.linalg.norm(v);n=v/length
    side=np.cross([1.,0,0],n)
    K=np.array([[0,-side[2],side[1]],[side[2],0,-side[0]],[-side[1],side[0],0]])
    return (np.eye(3)+K+K@K/(1+n[0]))@np.diag([length,w,w])
def flights(t,hatch=0):
    c=phase(t,.40,.62);M=roll(-9.*phase(t,.62,.77))
    origin=np.array([365.,-342.3-33.7*c,200.])
    yield 'Slide','FlushSkin',np.array([-83.*phase(t,.09,.38),1.25*phase(t,0,.09),0]),np.eye(3)
    length=0.
    for i in range(4):
        if i:length+=89.446*phase(t,.69+.08*(i-1),.84+.08*(i-1))
        yield 'Ext'+str(i),'RoofFlight'+str(i),origin+M@[0,-i*(2.85+1.05*c),-length],M@np.diag([1.,.64,1.])
        x=394. if i%2 else 336.;z=196. if i<2 else 107.
        seat=np.array([x,-340.7,z]);pin=origin+M@[x-365,0,z-200]
        yield 'Stem'+str(i),'ServiceBarrel',seat,rod(seat,pin,.82)
        y0=[-344.,-345.2,-343.5,-329.][i];y=y0+([-358.588,-358.392,-358.195,-341.829][i]-y0)*c
        z=[220.,247.,274.,300.][i];dz=z+(2.5*(1.-c) if i==0 else 0.)
        rot=[15,0,0,41][i]
        yield 'Tread'+str(i),'RoofStep',np.array([365,y,dz]),roll(-rot-(91-rot)*phase(t,.62,.82))
        for j,x in enumerate([339.,391.]):
            seat=np.array([x,[-340.7,-340.7,-336.9,-321.7][i],z])
            yield 'Pin'+str(2*i+j),'ServiceRod',seat,rod(seat,[x,y,dz],.58)
    h=73*phase(t,.49,.84)
    yield 'Grip','RoofHandrail',np.array([329.,-309.,306.6+h]),np.eye(3)
    for i,(y,z) in enumerate([(-309.,306.6),(-266.,313.5)]):
        v=np.array([329.,y,z-3.1])
        yield 'Guide'+str(i),'ServiceRod',v,rod(v,[329.,y,z+3.25+h],1.08)
    for k in ['RoofLid','RoofLidBack']:
        yield k,k,np.array([236.,-322.7815,-57.]),roll(60.*hatch)
    for k,x in enumerate([197.,236.]):
        yield 'Control'+str(k),'ServiceController',np.array([x,-323.3222,-33.0635]),roll(30.)@np.diag([.72,.8,.77])
    yield 'LiftPump','ServicePump',np.array([275.,-322.0232,-32.3135]),roll(30.)*.65
    yield 'Pocket','RoofPocket',np.zeros(3),np.eye(3)
def arrangement(t):
    yield from legs(min(t*2.,1.))
    yield from flights(max(0,t*2.-1.),phase(t,.87,1.))
@lru_cache(maxsize=1)
def stock():
    names=list(dict.fromkeys(k for _,k,_,_ in arrangement(0)))
    return {g.name[7:]:replace(g,name=g.name[7:],p=g.p-g.pivot,pivot=np.zeros(3))
            for g in collect(catalog(),['SM_K01_'+k for k in names])}
def located(parts,assets=None):
    if assets is None:assets=stock()
    for n,k,p,m in parts:
        a=assets[k];b=a.p@m.T+p;normal=a.n@np.linalg.inv(m)
        normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1.e-14)
        left=np.linalg.det(m)<0
        yield replace(a,name=n,p=b,n=normal[:,::-1]if left else normal,idx=a.idx[:,::-1]if left else a.idx)
def sliding():
    from rib_loft import airlock
    for g in airlock():
        if g.name.startswith(('SM_n01115','SM_PortSkinAft')):
            yield 'aft',g
        if g.name.startswith(('SM_n01127','SM_PortSkinFwd')):
            yield 'fwd',g
def preview():
    # Row-major transforms from the same arrays tested for interference.
    # Convert X forward Y right Z up centimetres to Three +X right +Y up.
    axis=np.array([[0.,1.,0.],[0.,0.,1.],[-1.,0.,0.]])
    from apertures import upgrades
    trim=upgrades()
    spec={}
    static=list(sliding())
    pieces=[*stock().values(),*trim.values(),*[g for _,g in static]]
    for i,t in enumerate(np.linspace(0.,1.,101)):
        def scene():
            for n,k,p,m in arrangement(t):
                yield n,k,p,m
                if k in trim:yield 'Fit'+n,trim[k].name,p,m
            a=phase(t,.77,1.)
            sides={'aft':np.array([-95*a,0.,0.]),'fwd':np.array([95*a,0.,0.])}
            for side,g in static:yield g.name,g.name,sides[side],np.eye(3)
            for k in ('PortSkinFwd84','PortSkinAft84'):
                yield 'Fit'+k,trim[k].name,sides['fwd' if 'Fwd'in k else 'aft'],np.eye(3)
        for n,k,p,m in scene():
            matrix=np.column_stack((axis@m@axis.T,axis@p*.01))
            spec.setdefault(n,[k,[]])[1].append(matrix.reshape(-1).round(7).tolist())
    output=put('kes-motion',emit(pieces)[0])
    output['frames']=spec
    return output
