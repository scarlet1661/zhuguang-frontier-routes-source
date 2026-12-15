"""ZG-K01-FIRSTHAUL-PRESSFORM-48. Windscreen outer pillar strip, hull cm.

    foundations, fixed = refine(foundations, fixed)

Only the two `Retainer` skins (starboard `Retainer`, port `Retainer_L`) are moved.
Vertex count, triangles, order, names, pivots and every other skin are returned
untouched. Nothing is read from disk: all references are measured on the skins
passed in, on the real pillar of SM_K01_ForwardShell829.

What is wrong in the source (see README): the strip is lofted from its own
station table and is not parallel to the pillar it sits on. Against the pillar's
own steel band it wanders 3.1 cm, its height over the painted face varies by
2.8 cm, its head runs 13 cm past the pillar head over the brow gasket and its
foot first sinks into the pillar and then hangs 25 cm past the straight pillar.

The repair keeps the strip's section and re-seats it:
  lane    outboard edge on the inboard edge of the pillar's steel band (LAP over it)
  height  top a constant RISE above the painted pillar face
  head    ends at the lower edge of the brow gasket
  foot    ends on the straight part of the pillar, above its foot flare
The parts of the old strip beyond the pillar are folded into two END cm returns.
"""
from dataclasses import replace
import numpy as np

SHELL='SM_K01_ForwardShell829'
BROW='GlazingLand'
SEAL,FACE,BAND='K01_WindowSeal','K01_PressFrame','K01_FootSteel'
T=np.array([799.018,0.,243.964])          # top centre of the centre pane
DOWN=np.array([907.623,0.,152.067])-T     # down the centre pane
DOWN/=np.linalg.norm(DOWN)
LAP=.12        # strip edge over the steel band edge, so no paint sliver shows
RISE=1.75      # strip top above the painted face (mean of the source, 1.3..2.5)
END=1.5        # length of each folded end return
GOOD=(4.,108.) # source stations where the strip section is undisturbed
STEP=4.

def _unit(v):return v/np.linalg.norm(v)

def _cut(tri,origin,axis,a):
    """Points where triangle edges cross the plane (p-origin).axis = a."""
    d=(tri-origin)@axis-a
    out=[]
    for i,j in ((0,1),(1,2),(2,0)):
        m=d[:,i]*d[:,j]<0
        k=d[m,i]/(d[m,i]-d[m,j])
        out.append(tri[m,i]+k[:,None]*(tri[m,j]-tri[m,i]))
    return np.concatenate(out)

def _faces(skin,slot,up,box):
    t=skin.xyz
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    q=(t-T)@box.T
    keep=(np.array(skin.slots,dtype=object)[skin.mat]==slot)&(n@up>.5)
    keep&=(q[:,:,1].min(1)>160)&(q[:,:,1].max(1)<200)&(q[:,:,0].min(1)>-14)&(q[:,:,0].max(1)<150)&(q[:,:,2].max(1)>-14)
    return t[keep],n[keep]

def survey(shell,brow,strip):
    """Pillar frame and station tables for one side (pass starboard-handed skins).
    Frame: e1 down the pillar along its seal, e3 out of the painted face, e2 outboard."""
    box=np.array([DOWN,[0,1.,0],np.cross(DOWN,[0,1.,0])])
    face,fn=_faces(shell,FACE,box[2],box)
    area=np.linalg.norm(np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0]),axis=1)
    out=_unit((fn*area[:,None]).sum(0))
    seal,_=_faces(shell,SEAL,out,box)
    band,_=_faces(shell,BAND,out,box)
    # Axis: the outboard edge of the inboard seal at two stations.
    ends=[]
    for u in (8.,112.):
        p=_cut(seal,T,DOWN,u)
        ends.append(p[p[:,1].argmax()])
    e1=_unit(ends[1]-ends[0])
    e3=_unit(out-e1*(out@e1))
    e2=np.cross(e3,e1)
    if e2[1]<0:raise ValueError('pillar frame handedness')
    O=ends[0]-e1*8.
    E=np.array([e1,e2,e3])
    def row(tri,a):
        p=_cut(tri,O,e1,a)
        return (p-O)@E.T if len(p) else None
    st=np.arange(-28.,160.,STEP)
    rows=[]
    for a in st:
        s,f,b,r=(row(x,a) for x in (seal,face,band,strip.xyz))
        rows.append((a,
            s[:,1].max() if s is not None else np.nan,        # seal edge
            b[:,1].min() if b is not None else np.nan,        # steel band inboard edge
            b[:,1].max() if b is not None else np.nan,
            f[:,1].max()-f[:,1].min() if f is not None else np.nan,
            f[:,2].max() if f is not None else np.nan,        # face height
            r[:,1].min() if r is not None else np.nan,
            r[:,1].max() if r is not None else np.nan,
            r[:,2].max() if r is not None else np.nan))
    tab=np.array(rows)
    # Head: last station where the brow still covers the lane.
    bt=brow.xyz
    q=(bt-O)@E.T
    bandin=np.nanmedian(tab[:,2])
    near=(q[:,:,1].max(1)>bandin-5.)&(q[:,:,1].min(1)<bandin+.5)&(q[:,:,0].min(1)<20.)&(q[:,:,2].max(1)>np.nanmin(tab[:,5])-6.)
    head=-np.inf
    facez=lambda a:np.interp(a,tab[~np.isnan(tab[:,5]),0],tab[~np.isnan(tab[:,5]),5])
    for a in np.arange(-24.,10.,.25):
        p=_cut(bt[near],O,e1,a)
        if not len(p):continue
        p=(p-O)@E.T
        p=p[(p[:,1]>bandin-4.6)&(p[:,1]<bandin+.2)]
        if len(p) and p[:,2].max()>facez(a)-.3:head=a
    # Foot: last station of the straight pillar (constant face width, band present).
    wide=np.nanmedian(tab[:,4])
    ok=(~np.isnan(tab[:,2]))&(np.abs(tab[:,4]-wide)<.3)
    foot=tab[ok,0].max()-1.
    return dict(O=O,E=E,table=tab,head=float(head+.25),foot=float(foot))

def _seat(strip,m):
    O,E,tab=m['O'],m['E'],m['table']
    p=(strip.p-O)@E.T
    a,c,h=p.T
    has=~np.isnan(tab[:,6])
    sa=tab[has,0];centre=.5*(tab[has,6]+tab[has,7]);top=tab[has,8]
    width=np.median((tab[has,7]-tab[has,6])[(sa>GOOD[0])&(sa<GOOD[1])])
    hold=lambda x:np.clip(x,*GOOD)
    c0=lambda x:np.interp(hold(x),sa,centre)
    t0=lambda x:np.interp(hold(x),sa,top)
    pil=~np.isnan(tab[:,2])&~np.isnan(tab[:,5])
    pa=tab[pil,0]
    lane=lambda x:np.interp(x,pa,tab[pil,2])+LAP-.5*width
    rise=lambda x:np.interp(x,pa,tab[pil,5])+RISE
    lo,hi=a.min(),a.max()
    knots=[lo,GOOD[0],GOOD[1],hi]
    to=[m['head'],m['head']+END,m['foot']-END,m['foot']]
    run=lambda x:np.interp(x,knots,to)
    def place(a,c,h):
        b=run(a)
        return np.stack([b,c-c0(a)+lane(b),h-t0(a)+rise(b)],-1)
    new=place(a,c,h)
    # Normals: inverse transpose of d(new)/d(a,c,h), by central differences in a.
    n=strip.n@E.T
    ia=strip.p[strip.idx]@E[0]-O@E[0]
    d=(place(ia+.05,0*ia,0*ia)-place(ia-.05,0*ia,0*ia))/.1
    n1=(n[...,0]-d[...,1]*n[...,1]-d[...,2]*n[...,2])/np.maximum(d[...,0],1e-6)
    nn=np.stack([n1,n[...,1],n[...,2]],-1)
    nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-12)
    return replace(strip,p=new@E+O,n=nn@E)

def _flip(s):
    k=np.array([1.,-1.,1.])
    # Mirror in y and reverse the winding, so a second flip restores the order.
    return replace(s,p=s.p*k,n=(s.n*k)[:,::-1],idx=s.idx[:,::-1])

def measure(foundations,fixed):
    """Starboard and port survey dictionaries, for checking."""
    shell=next(s for s in foundations if s.name==SHELL)
    brow=next(s for s in fixed if s.name==BROW)
    out={}
    for s in fixed:
        if s.name not in ('Retainer','Retainer_L'):continue
        port=s.p[:,1].mean()<0
        out[s.name]=survey(_flip(shell) if port else shell,_flip(brow) if port else brow,_flip(s) if port else s)
    return out

def refine(foundations,fixed):
    shell=next(s for s in foundations if s.name==SHELL)
    brow=next(s for s in fixed if s.name==BROW)
    result=[]
    for s in fixed:
        if s.name in ('Retainer','Retainer_L'):
            port=s.p[:,1].mean()<0
            a,b,c=(_flip(x) if port else x for x in (shell,brow,s))
            c=_seat(c,survey(a,b,c))
            s=_flip(c) if port else c
        result.append(s)
    if sum(s.name in ('Retainer','Retainer_L') for s in result)!=2:
        raise ValueError('windscreen strips not found')
    return list(foundations),result
