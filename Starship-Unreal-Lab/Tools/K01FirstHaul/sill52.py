"""ZG-K01-FIRSTHAUL-SILL-52. Top corners of the stern door frame, hull cm.

    a, b, c = fit(base, fixed, still)     # first three of cladding.press_glass(), GASKET-51 already in

The frame's top flange stops free at x -1144. Over the middle (|y| < 125) the hull
stands 1.5-2.4 cm ahead of it: an ordinary joint, left alone. Towards each corner
the hull falls away and the joint opens to about 13 cm; the skins are single sided, so
from ahead and above one looks through it. Only those two corners are closed:

  SternLedge_R/_L   'toolCast'  joggled strip under the frame's own free edge. Gives
                    the flange a thickness and carries the seal and the panel.
  SternReturn_R/_L  'primer'    0.8 panel, flush with the flange, running to the hull
                    (and short of the afterdeck cowling); an end web closes the
                    open nose of SternCheek. Three quarter-turns in rim/rail.
  SternSeal_R/_L    'toolGrip'  recessed beads: frame side and hull side.

base and still come back as new lists of the same objects, fixed gains six skins.
Nothing is modified in place, no file is read or written, cladding is not imported.
"""
import numpy as np
from rib_loft import Skin

HULL,CHEEK,COWL='part_02484','SternCheek_R','RecuperatorCowling'
LIP=-1144.        # free edge of the frame flange
START=136.        # |y| where the joint has opened to about 3.5 cm
END=-6.9          # along the chamfer, (y-z)/sqrt2: tucked just under the cheek's nose
SEAM=.7           # visible joints, frame side and hull side
SHEET=.8
RISE=.05          # panel climbs towards the hull so it drains aft
HEADS=(188.,212.,236.5)

def _tri(s,side):return s.xyz*[1.,side,1.]
def _near(t,lo,hi):return t[((t.max(1)>lo)&(t.min(1)<hi)).all(1)]
def _hits(t,q,ax):
    """Sorted coordinates `ax` where the line through q (other two axes) meets t."""
    uv=[i for i in range(3) if i!=ax];p=t[:,:,uv];q=np.asarray(q,float)+[.0113,.0171]
    m=((p.max(1)>=q)&(p.min(1)<=q)).all(1);w=t[m];p=p[m];A,B,C=p[:,0],p[:,1],p[:,2]
    d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(B[:,1]-A[:,1]);k=abs(d)>1e-9
    A,B,C,d,w=A[k],B[k],C[k],d[k],w[k];r=q-A
    g=(r[:,0]*(C-A)[:,1]-(C-A)[:,0]*r[:,1])/d;h=((B-A)[:,0]*r[:,1]-r[:,0]*(B-A)[:,1])/d
    i=(g>=-1e-9)&(h>=-1e-9)&(g+h<=1+1e-9)
    return np.sort((w[:,0,ax]+g*(w[:,1,ax]-w[:,0,ax])+h*(w[:,2,ax]-w[:,0,ax]))[i])
def _smooth(p,w):
    p=np.asarray(p,float);o=p.copy();n=len(p)
    for i in range(n):
        k=min(w,i,n-1-i);o[i]=p[i-k:i+k+1].mean(0)
    return o

class _Out:
    def __init__(self):self.t=[];self.n=[];self.s=[]
    def sweep(self,L,slot,pairs=False):
        """Closed solid through equal loops L[station][corner]; smooth along the run,
        creased at the corners. pairs: first half of the loop is the top line, second
        half the bottom line backwards (for sections that are not convex)."""
        L=np.asarray(L,float);k,m=L.shape[:2];D=np.gradient(L,axis=0) if k>2 else np.repeat((L[-1]-L[0])[None],k,0)
        T=[];N=[]
        for j in range(m):
            e=(j+1)%m;n=np.cross(D[:,j]+D[:,e],L[:,e]-L[:,j]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
            a,b,c,d=L[:-1,j],L[1:,j],L[1:,e],L[:-1,e]
            for q,r in (((a,b,c),(n[:-1],n[1:],n[1:])),((a,c,d),(n[:-1],n[1:],n[:-1]))):T.append(np.stack(q,1));N.append(np.stack(r,1))
        for i,flip in ((0,1),(-1,0)):
            P=L[i]
            c=[(j,j+1,m-1-j-1) for j in range(m//2-1)]+[(j,m-1-j-1,m-1-j) for j in range(m//2-1)] if pairs else [(0,j,j+1) for j in range(1,m-1)]
            # a loop edge j->j+1 runs forward in the side strips at station 0, so the first cap runs it backward
            q=np.array([P[list(x)] for x in c]);q=q if flip==0 else q[:,::-1]
            n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
            T.append(q[:,::-1]);N.append(np.repeat(-n[:,None],3,1))
        T=np.concatenate(T);N=np.concatenate(N)
        if np.einsum('ij,ij->',T[:,0]-T[0,0],np.cross(T[:,1]-T[0,0],T[:,2]-T[0,0]))<0:T=T[:,::-1];N=N[:,::-1]
        f=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);l=np.linalg.norm(f,axis=1);ok=l>1e-8;T,N,f=T[ok],N[ok],f[ok]/l[ok,None]
        a=np.einsum('ikj,ij->ik',N,f)<0;N=np.where(a[:,:,None],-N,N)
        self.t.append(T);self.n.append(N);self.s+=[slot]*len(T)
    def head(self,p,n,slot,r,h,sink=.3,sides=20):
        n=n/np.linalg.norm(n);u=np.cross(n,[1.,0,0]);u/=np.linalg.norm(u);v=np.cross(n,u);a=np.arange(sides)*2*np.pi/sides
        ring=np.cos(a)[:,None]*u+np.sin(a)[:,None]*v
        self.sweep([p-n*sink+ring*r,p+n*(h-.12)+ring*r,p+n*h+ring*(r-.15)],slot)
    def skin(self,name,side):
        t=np.concatenate(self.t);n=np.concatenate(self.n)
        if side<0:t=(t*[1.,-1.,1.])[:,::-1];n=(n*[1.,-1.,1.])[:,::-1]
        w=list(dict.fromkeys(self.s))
        return Skin(name,np.zeros(3),t.reshape(-1,3).copy(),n.copy(),np.arange(len(t)*3).reshape(-1,3),np.array([w.index(x) for x in self.s],dtype=np.int32),w)

def survey(base,fixed):
    """Rails for both sides at once (starboard-handed): the tighter side rules."""
    hull=next(s for s in base if s.name==HULL);H=[_near(_tri(hull,e),[-1165,120,225],[-1085,262,300]) for e in (1.,-1.)]
    cowl=next(s for s in fixed if s.name==COWL);K=_near(cowl.xyz,[-1165,120,225],[-1085,262,300])
    ahead=[np.concatenate([h[h[:,:,0].min(1)>LIP-2.],K]) for h in H]          # everything a panel can run into
    frame=[h[h[:,:,0].max(1)<LIP+.4] for h in H]
    def lip(y):
        z=[]
        for f in frame:
            v=[q for q in _hits(f,[LIP-.25,y],2) if q>245]
            if v:z.append(max(v))
        return np.mean(z) if z else np.nan
    y=np.arange(START-4,252.,1.);z=np.array([lip(v) for v in y]);k=np.isfinite(z);y,z=y[k],_smooth(_smooth(z[k][:,None],2),2)[:,0]
    s=np.r_[0,np.cumsum(np.hypot(np.diff(y),np.diff(z)))];q=np.linspace(0,s[-1],int(s[-1])+1);y,z=np.interp(q,s,y),np.interp(q,s,z)
    g=(y>=START)&((y-z)/2**.5<=END);y,z=y[g],z[g]
    t=np.column_stack([np.gradient(y),np.gradient(z)]);t=_smooth(t,3);t/=np.linalg.norm(t,axis=1,keepdims=True);m=np.column_stack([-t[:,1],t[:,0]])
    def reach(n):
        """First thing ahead of the lip at height n above the flange."""
        o=[]
        for (a,b),(c,e) in zip(np.column_stack([y,z]),m):
            v=[w for h in ahead for w in _hits(h,[a+c*n,b+e*n],0) if w>LIP+.2];o.append(min(v) if v else np.nan)
        return np.array(o)
    def under(x):
        """Frame skin relative to the flange line at station x, along m; the lower side."""
        o=[]
        for a,b,e in zip(y,z,m[:,1]):
            v=[]
            for f in frame:
                w=[r for r in _hits(f,[x,a],2) if abs(r-b)<6]
                if w:v.append((max(w)-b)*e)
            o.append(min(v) if v else 0.)
        return np.minimum(np.array(o),0)
    return dict(y=y,z=z,m=m,t=t,reach=reach,under=under,H=H)

def _low(v,w=2):return _smooth(np.min([np.roll(v,k) if not k else np.r_[v[k:],[v[-1]]*k] if k>0 else np.r_[[v[0]]*-k,v[:k]] for k in range(-w,w+1)],0)[:,None],w)[:,0]

def build(base,fixed):
    S=survey(base,fixed);y,z,m=S['y'],S['z'],S['m'];at=lambda x,n:np.column_stack([np.broadcast_to(x,y.shape),y+m[:,0]*n,z+m[:,1]*n])
    loop=lambda P:np.stack([at(x,n) for x,n in P],1)
    x0=LIP+SEAM;top=_low(np.nanmin([S['reach'](n) for n in (-SHEET,-.3,.1,.45)],0));x1=top-SEAM
    if (x1-x0).min()<1.2:raise ValueError('joint tighter than surveyed')
    r=(x1-x0)*RISE
    pan=_Out();pan.sweep(loop([(x0,-.55),(x0,-.2),(x0+.2,0*r),(x1-.2,r),(x1,r-.2),(x1,r-SHEET),(x0+.25,0*r-SHEET)]),'primer')
    # ledge: hugs the underside of the flange, then joggles down to pass under the panel
    lap=_low(np.min([S['under'](x) for x in (-1147.4,-1146.2,-1145.,-1144.3)],0))-.14
    low=_low(np.nanmin([S['reach'](n) for n in (-2.1,-1.6,-1.1)],0))-.6
    xl=np.minimum(x0+4.3,low);d0=np.minimum(-1.02,lap-.55)
    led=_Out();led.sweep(loop([(LIP-3.2,lap),(LIP-.35,lap),(LIP+.12,d0),(xl,d0),(xl,d0-.8),(LIP-.35,d0-.8),(LIP-.8,lap-.8),(LIP-3.2,lap-.8)]),'toolCast',True)
    seal=_Out();seal.sweep(loop([(LIP+.16,d0+.04),(LIP+.16,-.5),(LIP+.3,-.38),(x0-.18,-.38),(x0-.05,-.5),(x0-.05,d0+.04)]),'toolGrip')
    face=lambda n:_low(np.nanmin([S['reach'](n+k) for k in (-.1,.1)],0))-.1
    fa,fb=face(-.75),face(-.25)
    k=np.minimum(fa,fb)-x1>.25
    if not k.all():raise ValueError('hull bead has no room')
    seal.sweep(loop([(x1+.05,-.75+0*r),(x1+.05,r*.6-.45),(x1+.2,r*.6-.3),(fb-.1,r*.2-.3),(fb,-.42+0*r),(fa,-.75+0*r)]),'toolGrip')
    for h in HEADS:
        i=np.argmin(abs(y-h));p=at(x0+2.3,2.1*RISE)[i];n=np.array([-RISE,*m[i]]);pan.head(p,n,'rim',1.75,.16);pan.head(p,n,'rail',1.12,.34)
    _web(pan,S,fixed,x0,x1[-1],r[-1])
    return pan,led,seal,S

def _web(pan,S,fixed,x0,x1,r):
    """Flat end web between frame flange / panel and the inside of the cheek's nose."""
    y,z,t,m=S['y'][-1],S['z'][-1],S['t'][-1],S['m'][-1];R=np.array([[1,0,0],[0,*t],[0,*m]]);o=np.array([0,y,z])
    ck=(next(s for s in fixed if s.name==CHEEK).xyz-o)@R.T;H=[(h-o)@R.T for h in S['H']]
    xs=np.arange(-1158.,-1124.,.6);rows=[]
    for x in xs:
        up=[];lo=[]
        for a in (-.15,.3,.75):
            v=[w for w in _hits(ck,[x,a],2) if -4<w<16];up.append(min(v) if v else np.nan)
            c=max(up[-1],0) if v else 0
            for h in H:lo+=[w for w in _hits(h,[x,a],2) if -5<w<c+3]
        if not np.isfinite(up).all():continue
        b=max(lo,default=-9.)+.35
        if x>x0-.3:b=max(b,r+.06)
        rows.append((x,b,min(up)-.35))
    Q=np.array(rows);ok=(Q[:,2]-Q[:,1]>.35)&(Q[:,1]>-3)
    i=np.flatnonzero(ok);runs=np.split(i,np.flatnonzero(np.diff(i)>1)+1);i=max(runs,key=len);Q=Q[i]
    if len(Q)<8:raise ValueError('cheek nose moved, resurvey')
    put=lambda a,x,n:np.array([x,a,n])@R+o
    pan.sweep([[put(0.,x,b),put(0.,x,c),put(.6,x,c),put(.6,x,b)] for x,b,c in Q],'primer')

def fit(base,fixed,still):
    names={s.name for s in fixed}
    if CHEEK not in names:raise ValueError('GASKET-51 must be fitted first')
    if any(n.startswith(('SternReturn_','SternLedge_','SternSeal_')) for n in names):raise ValueError('already fitted')
    pan,led,seal,_=build(base,fixed);new=[]
    for side,tag in ((1.,'R'),(-1.,'L')):new+=[led.skin('SternLedge_'+tag,side),pan.skin('SternReturn_'+tag,side),seal.skin('SternSeal_'+tag,side)]
    return list(base),list(fixed)+new,list(still)
