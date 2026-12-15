"""ZG-K01-FIRSTHAUL-MULLION-50. Windscreen centre mullions, hull cm.

    base, fixed, still = glaze(base, fixed, still)

Inputs are not modified: new lists are returned, a changed Skin is a new object.
No file is read and cladding is not imported.

What the source has (README has the numbers)
  The two centre mullions are not parts of their own. Their outside face is a
  flat 4.5 cm box strap in batch_013_part_02460 (slot mat_0239) laid over the
  one-piece front glass. It stands 0.6 to 1.35 cm over the glass, its side
  walls go 0.4 cm down through the glass, it has no seal line on either side,
  its top runs through the tip of the brow lip of GlazingLand and its bottom
  runs up the bevel of the lower frame. Under its upper third the inner liner
  batch_010_part_01838 stands up to 0.35 cm out through the glass.

What glaze() does
  still   batch_013_part_02460 loses the faces of those two straps (nothing else).
  fixed   + MullionCap_R, MullionCap_L, each one closed solid in three slots:
            primer    pressure cap
            toolGrip  a wiper seal along each side, from the brow lip to the
                      lower glass seal
            toolCast  head shoe mitred to the chamfer of the brow lip, foot shoe
                      that rides over the lower glass seal and is mitred to the
                      bevel of the lower frame
  base    returned as a new list of the same objects.
The cap is seated on whatever is highest under it (glass, or the liner where
that stands through the glass) and never leaves the footprint of the old strap.
"""
from dataclasses import replace
import numpy as np
from rib_loft import Skin

T=np.array([799.018,0.,243.964])          # top centre of the front pane
DOWN=np.array([907.623,0.,152.067])-T
DOWN/=np.linalg.norm(DOWN)
SIDE=np.array([0.,1.,0.])
OUT=np.cross(DOWN,SIDE)                   # out of the glass
FRAME=np.array([DOWN,SIDE,OUT])
POST='batch_013_part_02460'
GLASS='batch_010_part_01822'
SEALS='batch_010_part_01839'
LOWER='batch_010_part_01838'
SEAL=(.55,.45)    # wiper seal width and height over the glass, each side
CAP=1.4           # cap top above the glass
THIN=(.5,.12)     # least cap / seal thickness where the inner bar stands through the glass
BEVEL=.4
SEAT=.04          # underside above the highest thing beneath it
HEAD=3.4          # head shoe length
FOOT=2.6          # foot shoe length before the lower glass seal
MITRE=(.4,.25)    # shoe end faces in front of the brow chamfer / the lower frame bevel
SKIRT=.12         # width of the seal lip that reaches down to the glass at the strap edge
SLIT=.03          # between a seal and the cap body

def _cut(tri,origin,axis,a):
    d=(tri-origin)@axis-a
    out=[]
    for i,j in ((0,1),(1,2),(2,0)):
        m=d[:,i]*d[:,j]<0
        k=d[m,i]/(d[m,i]-d[m,j])
        out.append(tri[m,i]+k[:,None]*(tri[m,j]-tri[m,i]))
    return np.concatenate(out)

def strap(post,side):
    """Triangle mask of one centre strap in the post skin; side +1 starboard."""
    q=(post.xyz*[1.,side,1.]-T)@FRAME.T
    return (q[:,:,1].min(1)>60)&(q[:,:,1].max(1)<100)&(q[:,:,0].max(1)>-5)&(q[:,:,0].min(1)<150)

def survey(fixed,still,side):
    """One strap and what it meets, starboard-handed, in pane coordinates
    (u down the pane, v across, h out of the glass plane at the pane centre)."""
    k=np.array([1.,side,1.])
    post=next(s for s in still if s.name==POST)
    tri=(post.xyz*k)[strap(post,side)]
    q=(tri-T)@FRAME.T
    lo,hi=q[:,:,0].min(),q[:,:,0].max()
    rows=[]
    for u in np.arange(np.ceil(lo)+.37,hi,2.):
        c=(_cut(tri,T,DOWN,u)-T)@FRAME.T
        if not len(c):continue
        rows.append((u,c[:,1].min(),c[:,1].max(),c[c[:,1]<c[:,1].min()+.02,2].max(),c[c[:,1]>c[:,1].max()-.02,2].max()))
    r=np.array(rows)
    wide=np.median(r[:,2]-r[:,1])
    full=np.abs((r[:,2]-r[:,1])-wide)<.08                 # stations with the whole strap
    su,sv=r[full,0],.5*(r[full,1]+r[full,2])               # its centre line; it is not straight
    su=np.r_[su[0]-50.,su,su[-1]+50.]                      # carried on straight past both ends
    sv=np.r_[sv[0]-50.*(sv[1]-sv[0])/(su[2]-su[1]),sv,sv[-1]+50.*(sv[-1]-sv[-2])/(su[-2]-su[-3])]
    centre=lambda u:np.interp(u,su,sv)
    g=(next(s for s in still if s.name==GLASS).xyz*k-T)@FRAME.T
    g=g[(g[:,:,1].min(1)<centre(70.)+12)&(g[:,:,1].max(1)>centre(70.)-12)]
    A,B,C=g[:,0],g[:,1],g[:,2]
    den=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1])
    ok=np.abs(den)>1e-12;den=np.where(ok,den,1.)
    def glass(u,v):
        """Height of the outer glass surface; past the glass edge the nearest station is used."""
        for step in range(400):
            a=((B[:,1]-C[:,1])*(u-C[:,0])+(C[:,0]-B[:,0])*(v-C[:,1]))/den
            b=((C[:,1]-A[:,1])*(u-C[:,0])+(A[:,0]-C[:,0])*(v-C[:,1]))/den
            hit=ok&(a>=0)&(b>=0)&(a+b<=1)
            if hit.any():return float((a[hit]*A[hit,2]+b[hit]*B[hit,2]+(1-a[hit]-b[hit])*C[hit,2]).max())
            u+=.1 if u<70 else -.1
        raise ValueError('no glass under the strap')
    seals=(next(s for s in still if s.name==SEALS).xyz*k-T)@FRAME.T
    liner=(next(s for s in still if s.name==LOWER).xyz*k-T)@FRAME.T
    under=np.concatenate([seals,liner[liner[:,:,0].max(1)<hi-4.]])          # liner without the lower frame
    under=under[(under[:,:,1].min(1)<centre(70.)+6)&(under[:,:,1].max(1)>centre(70.)-6)&(under[:,:,0].max(1)>lo-2)&(under[:,:,0].min(1)<hi+2)]
    P,Q,R=under[:,0],under[:,1],under[:,2]
    dun=(Q[:,1]-R[:,1])*(P[:,0]-R[:,0])+(R[:,0]-Q[:,0])*(P[:,1]-R[:,1])
    oku=np.abs(dun)>1e-12;dun=np.where(oku,dun,1.)
    def ground(u,v):
        """Highest of glass, inner liner and glass seal, as far as they stay under 1.2 over the glass."""
        z=glass(u,v)
        a=((Q[:,1]-R[:,1])*(u-R[:,0])+(R[:,0]-Q[:,0])*(v-R[:,1]))/dun
        b=((R[:,1]-P[:,1])*(u-R[:,0])+(P[:,0]-R[:,0])*(v-R[:,1]))/dun
        hit=oku&(a>=0)&(b>=0)&(a+b<=1)
        if hit.any():
            h=a[hit]*P[hit,2]+b[hit]*Q[hit,2]+(1-a[hit]-b[hit])*R[hit,2]
            h=h[h<z+1.2]
            if len(h):z=max(z,float(h.max()))
        return z
    def section(skin,near):
        """(u, height over the glass) where a skin crosses the strap centre plane near station `near`."""
        c=(_cut(skin.xyz*k,T,SIDE,float(centre(near)))-T)@FRAME.T
        c=c[np.abs(c[:,0]-near)<14]
        h=c[:,2]-np.array([glass(a,b) for a,b in c[:,:2]])
        return np.unique(np.round(np.c_[c[:,0],h],3),axis=0)
    lip=section(next(s for s in fixed if s.name=='GlazingLand'),lo)
    lip=lip[(lip[:,1]>.1)&(lip[:,1]<3.)]                   # underside, chamfer and edge of the brow lip
    edge=lip[lip[:,0]>lip[:,0].max()-.12];edge=edge[np.argmin(edge[:,1])]
    tip=lip[lip[:,0]>edge[0]-2.5];tip=tip[np.argmin(tip[:,1])]
    seal=section(next(s for s in still if s.name==SEALS),hi)
    seal=seal[(seal[:,1]>-.05)&(seal[:,1]<1.)]             # lower glass seal, a low ramp
    frame=section(next(s for s in still if s.name==LOWER),hi)
    frame=frame[(frame[:,1]>.2)&(frame[:,0]>=seal[:,0].max()-.01)]   # lower frame bevel
    old={'i':lambda u:float(np.interp(u,r[full,0],r[full,3])),'o':lambda u:float(np.interp(u,r[full,0],r[full,4]))}   # old strap top at its edges
    return dict(width=float(wide),centre=centre,line=np.c_[su[1:-1],sv[1:-1]],old=old,glass=glass,ground=ground,low=float(lo),high=float(hi),
                brow=np.array([tip,edge]),seal=seal,frame=frame[:2])

class _Mesh:
    def __init__(self):
        self.tri=[];self.slot=[]
    def loft(self,rings,slot,caps=(True,True),hub=0):
        """Tube through rings of equal length. Each ring runs anticlockwise in
        (across, out) seen from further down the pane, rings in station order.
        caps close the first / last ring as a fan from vertex `hub`."""
        rings=[np.asarray(r,float) for r in rings]
        n=len(rings[0])
        for a,b in zip(rings[:-1],rings[1:]):
            for i in range(n):
                j=(i+1)%n
                self._add((a[i],a[j],b[j]),slot);self._add((a[i],b[j],b[i]),slot)
        order=[(hub+i)%n for i in range(n)]
        for i in range(1,n-1):
            if caps[0]:self._add((rings[0][order[0]],rings[0][order[i+1]],rings[0][order[i]]),slot)
            if caps[1]:self._add((rings[-1][order[0]],rings[-1][order[i]],rings[-1][order[i+1]]),slot)
    def _add(self,t,slot):
        t=np.array(t)
        n=np.cross(t[1]-t[0],t[2]-t[0])
        if n@n<1e-12:return
        self.tri.append(t);self.slot.append(slot)
    def skin(self,name,side):
        t=np.array(self.tri)
        if side<0:t=(t*[1.,-1.,1.])[:,::-1]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        n/=np.linalg.norm(n,axis=1,keepdims=True)
        slots=sorted(set(self.slot))
        normals=np.repeat(n[:,None],3,1)
        # One rolled aluminium extrusion. Share along each face of the cap,
        # keeping the chamfer break, bedding relief and material changes sharp.
        ids=np.flatnonzero(np.array(self.slot)=='primer')
        groups={}
        for j in ids:
            for k,p in enumerate(t[j]):
                groups.setdefault(tuple(p),[]).append((j,k))
        for v in groups.values():
            values=n[[j for j,_ in v]]
            for j,k in v:
                smooth=values[values@n[j]>.965].sum(0)
                normals[j,k]=smooth/np.linalg.norm(smooth)
        return Skin(name,np.zeros(3),t.reshape(-1,3).copy(),normals,
                    np.arange(len(t)*3).reshape(-1,3),np.array([slots.index(s) for s in self.slot]),slots)

def _cap(m):
    g=_Mesh()
    w=m['width']
    a,b=SEAL[0],w-SEAL[0]
    near=np.array([0.,.04,.08,SKIRT,.25,.4,a])
    xs=np.unique(np.r_[np.linspace(0.,w,9),near,w-near])
    edge={'i':near[:4],'o':w-near[:4]}
    memo={}
    def bed(lo,hi):
        """Between stations lo and hi: the glass as a plane across the strap, how far that
        plane must rise to clear everything under the strap, and the ground under either edge lip."""
        key=(round(lo,4),round(hi,4))
        if key not in memo:
            us=np.unique(np.r_[np.arange(lo,hi,.25),hi])
            v=lambda u,x:m['centre'](u)-.5*w+x
            zg=np.array([[m['glass'](u,v(u,x)) for x in xs] for u in us])
            z=np.array([[m['ground'](u,v(u,x)) for x in xs] for u in us])
            tilt=float((zg[:,-1]-zg[:,0]).mean()/w)
            glass=float((zg-tilt*xs).max())
            lips={k:max(m['ground'](u,v(u,x)) for u in us for x in e) for k,e in edge.items()}
            memo[key]=(glass,tilt,float((z-tilt*xs).max())-glass,lips)
        return memo[key]
    def solid(u,lo,hi,station=None):
        """Cap section: seated on the bar where that stands out, top kept at CAP over the glass."""
        glass,tilt,lift,lips=bed(lo,hi)
        low=lift+SEAT;top=max(CAP,low+THIN[0]);cut=min(BEVEL,top-low-.06)
        pts=[(a,low),(b,low),(b,top-cut),(b-cut,top),(a+cut,top),(a,top-cut)]
        out=[]
        for x,h in pts:
            uu=station(h) if station else u
            out.append((uu,m['centre'](uu)-.5*w+x,glass+tilt*x+h))
        return np.array(out)@FRAME+T
    def seal(u,lo,hi,k):
        """Wiper seal section at one edge: lip down to the ground at the strap edge, top no
        higher than the old strap stood there."""
        glass,tilt,lift,lips=bed(lo,hi)
        x0,x1,x2=(0.,SKIRT,a-SLIT) if k=='i' else (w,w-SKIRT,b+SLIT)
        pl=lambda x:glass+tilt*x
        low=lift+SEAT                                           # seat plane over the glass plane
        foot=min(lips[k]+SEAT,pl(x0)+low)                       # lip bottom
        top=min(max(pl(x0)+SEAL[1],pl(x0)+low+THIN[1]),m['old'][k](u))
        top=max(top,pl(x0)+low+.05)
        # The rebate needs a real step even when the bedding is exactly flat.
        # Keep its outer lip on the same surface and raise only the inner heel.
        heel=max(foot+.031,pl(x1)+low)
        pts=[(x0,foot),(x1,foot),(x1,heel),(x2,pl(x2)+low),(x2,top+tilt*(x2-x0)),(x0,top)]
        # On the inboard edge the historical aperture sits above the glass.
        # Turn the inner half of the blade down onto the glass. Keep the
        # outboard sealing ridge and the 4.5 cm sight-line datum unchanged.
        if k=='i':
            dz=max(0.,min(.27,foot-m['glass'](u,m['centre'](u)-w*.5+x1)-.165))
            pts[1]=(x1,foot-dz)
            pts[2]=(x1,heel-dz)
        if k=='o':pts=[pts[3],pts[2],pts[1],pts[0],pts[5],pts[4]]
        return np.array([(u,m['centre'](u)-.5*w+x,z) for x,z in pts])@FRAME+T
    def run(us,make,*arg):
        us=list(us)
        return [make(u,us[max(i-1,0)],us[min(i+1,len(us)-1)],*arg) for i,u in enumerate(us)]
    (tu,th),(eu,eh)=m['brow']                                  # brow lip: tip and edge of its chamfer
    brow=lambda h:tu+(min(max(h,th),eh)-th)*(eu-tu)/(eh-th)+MITRE[0]
    (u1,h1),(u2,h2)=m['frame']                                 # lower frame bevel, two points up it
    bevel=lambda h:u1+(max(h,h1)-h1)*(u2-u1)/(h2-h1)-MITRE[1]
    s0=float(m['seal'][:,0].min())                             # where the lower glass seal starts
    n0=brow(SEAT);a0=n0+HEAD;f0=s0-FOOT;e0=bevel(SEAT)
    hs=np.r_[np.arange(brow(CAP)+.4,a0-.3,1.),a0]
    bs=np.r_[np.arange(np.ceil(a0)+.5,f0-.3,1.),f0]
    fs=np.r_[np.arange(f0+1.,s0-.4,1.),np.arange(s0-.3,e0-.1,.25)]
    rings=run(np.r_[hs,bs,fs],solid)
    i,j=len(hs)-1,len(hs)+len(bs)-1
    # A continuous finished crown over the separately fitted bed.
    # Symmetric, end-clamped smoothing in pane space, never below the land.
    runout=np.asarray(rings)[i:j+1,2:,:]
    rows=(runout-T)@OUT
    for _ in range(3):
        old=rows.copy()
        rows[1:-1]=.25*old[:-2]+.5*old[1:-1]+.25*old[2:]
    lift=np.clip(rows-(runout-T)@OUT,-.13,.13)
    for k,d in enumerate(lift):
        rings[i+k][2:]+=np.outer(d,OUT)
    # Head shoe, end face parallel to the brow chamfer.
    g.loft([solid(n0,n0-.1,n0+.5,brow)]+rings[:i+1],'toolCast',(True,False))
    # Pressure cap.
    g.loft(rings[i:j+1],'primer',(False,False))
    # Foot shoe: on the glass, over the seal ramp, end face parallel to the frame bevel.
    g.loft(rings[j:]+[solid(e0,e0-.25,e0+.05,bevel)],'toolCast',(False,True))
    # Wiper seals from the brow chamfer to the lower glass seal.
    ue=np.unique(np.r_[brow(SEAL[1]+.3),np.arange(np.ceil(n0)+1.,s0-.6,1.),s0-.08])
    g.loft(run(ue,seal,'i'),'toolGrip',hub=5)
    g.loft(run(ue,seal,'o'),'toolGrip',hub=4)
    return g
def glaze(base,fixed,still):
    post=next(s for s in still if s.name==POST)
    keep=~(strap(post,1)|strap(post,-1))
    cut=replace(post,p=post.p.copy(),idx=post.idx[keep].copy(),n=post.n[keep].copy(),mat=post.mat[keep].copy())
    new=[_cap(survey(fixed,still,side)).skin('MullionCap_'+tag,side) for side,tag in ((1,'R'),(-1,'L'))]
    return list(base),list(fixed)+new,[cut if s is post else s for s in still]
