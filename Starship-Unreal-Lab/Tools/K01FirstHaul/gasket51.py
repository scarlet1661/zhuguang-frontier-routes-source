"""ZG-K01-FIRSTHAUL-GASKET-51. Stern door frame to engine hood joint, hull cm.

    a, b, c = fit(base, fixed, still)     # the first three of cladding.press_glass()

Replaces the loose wedge plate that ThermalReturn carried over the frame shoulder
(its inboard side stood 4-7 cm proud as a vertical wall and it stopped dead at
z 166) with one pressed cheek per side:

  SternCheek_R/_L   'primer' sheet, 0.8 thick. Starts just outboard of the door
                    frame's rolled shoulder, runs to the hood's aft face, folds
                    forward on to the hull above, and below the hood tucks behind
                    the frame flank and closes the real slot between frame lip and
                    hull down to the lower corner, where the original frame already
                    runs into the foot block. Quarter-turn heads in rim/rail.
  SternGasket_R/_L  'toolGrip' elastomer, one recessed bead along the whole frame
                    seam and one between cheek and hood.

ThermalReturn keeps its dark hood return unchanged; only the wedge and its two
fasteners go. base and still come back as new lists with the same objects.
Nothing passed in is modified, no file is read, cladding is not imported.
"""
from dataclasses import replace
import numpy as np
from rib_loft import Skin

HULL,HOOD,OLD='part_02484','Haunch','ThermalReturn'
SHEET=.8          # cheek thickness
BED=.5            # sheet to the frame under it
REVEAL=.9         # seam width on the shoulder
PULL_Y=291.7      # nothing above the hood corner may stand outboard of this: the hood wall bulges to 292.5

def _tri(s,side):return s.xyz*[1.,side,1.]
def _near(t,lo,hi):return t[((t.max(1)>lo)&(t.min(1)<hi)).all(1)]
def _first(t,y,z,ax=0):
    """Lowest coordinate `ax` on t over each point of the other two axes (y,z)."""
    u,v=[i for i in range(3) if i!=ax];out=[]
    for q in np.column_stack([np.ravel(y),np.ravel(z)])+[.0113,.0171]:
        p=t[:,:,[u,v]];m=((p.max(1)>=q)&(p.min(1)<=q)).all(1);w=t[m];p=p[m]
        A,B,C=p[:,0],p[:,1],p[:,2]
        d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(B[:,1]-A[:,1]);k=abs(d)>1e-9
        A,B,C,d,w=A[k],B[k],C[k],d[k],w[k];r=q-A
        g=(r[:,0]*(C-A)[:,1]-(C-A)[:,0]*r[:,1])/d;h=((B-A)[:,0]*r[:,1]-r[:,0]*(B-A)[:,1])/d
        i=(g>=-1e-9)&(h>=-1e-9)&(g+h<=1+1e-9)
        x=w[:,0,ax]+g*(w[:,1,ax]-w[:,0,ax])+h*(w[:,2,ax]-w[:,0,ax])
        out.append(x[i].min() if i.any() else np.nan)
    return np.array(out)

# Stations from the top of the frame chamfer down to the lower corner.
# seam (y,z) just outboard of the frame shoulder; None = x from the measured frame.
# fold (x,y,z) outer edge of the visible panel; toe (x,y,z) end of the forward return.
# toe None = the sheet runs straight out on the hull. 'hull+d' = d aft of the measured hull at that (y,z).
ROWS=[
 # seam y,   z,    x       fold x     y      z       toe x      y      z
 (246.6, 256.8, None,   'hull+14', 251.0, 264.0,  'hull+1.6',253.0, 267.0),
 (251.2, 251.0, None,   'hull+2.6',263.5, 273.0,  None,0,0),
 (253.6, 247.5, None,   'hull+3.0',278.0, 281.0,  None,0,0),
 (255.6, 243.5, None,   'hull+2.6',PULL_Y,287.0,  None,0,0),
 (257.9, 232.5, None,   -1156.3,  PULL_Y, 240.5,  -1154.8,   PULL_Y,240.5),   # crease: over the dark return's top edge
 (258.2, 226.0, None,   -1156.3,  PULL_Y, 227.5,  -1154.8,   PULL_Y,227.5),
 (258.2, 219.0, None,   -1156.3,  293.0, 219.5,   -1154.8,   293.0, 219.5),
 (258.2, 201.0, None,   -1156.3,  306.2, 200.5,   -1154.8,   306.2, 200.5),
 (258.2, 184.0, None,   -1156.3,  315.3, 185.4,   -1154.8,   315.0, 183.6),
 (258.2, 174.0, None,   -1156.6,  303.0, 175.8,   'hull+1.1',303.0, 166.0),
 (258.6, 163.0, None,   -1156.9,  283.5, 160.5,   'hull+1.1',286.0, 148.0),
 (262.1, 154.5, -1157.6,-1154.6,  270.3, 150.5,   'hull+1.6',277.0, 139.0),
 (264.6, 146.0, -1149.8,-1148.9,  268.0, 144.0,   'hull+1.6',272.8, 137.5),
 (264.0, 92.0,  -1149.4,-1148.5,  267.4, 92.0,    'hull+1.6',272.8, 92.0),
 (263.7, 79.0,  -1148.8,-1147.9,  267.1, 79.0,    'hull+1.6',272.4, 79.0),
 (262.8, 68.0,  -1146.8,-1146.0,  266.1, 68.0,    -1138.6,   271.0, 68.0),
 (262.2, 56.0,  -1143.8,-1143.2,  265.2, 56.0,    -1138.6,   268.8, 56.0),
]
FASTENERS=[(268.,221.),(284.5,221.),(268.,178.),(302.,188.)]   # main panel, read straight from aft
FLANK=[(.55,126.),(.55,84.)]                                   # on the flank return: share of fold-to-toe, z

def _smooth(p,w):
    """Box average along axis 0 over +-w rows, ends held."""
    n=len(p);o=p.copy()
    for i in range(n):
        k=min(w,i,n-1-i);o[i]=p[i-k:i+k+1].mean(0)
    return o

def design(base,fixed):
    """Shared starboard-handed rails; the two sides differ by less than the bed."""
    lo,hi=[-1200,215,20],[-1070,335,320]
    hull=[_near(_tri(next(s for s in base if s.name==HULL),e),lo,hi) for e in (1.,-1.)]
    aft=lambda y,z:np.nanmin([_first(h,y,z) for h in hull],0)
    R=[]
    for sy,sz,sx,fx,fy,fz,tx,ty,tz in ROWS:
        if sx is None:
            g=np.array([(sy+i*.9,sz+j*1.2) for i in (-.2,.4,1.,2.) for j in (-1,0,1)])
            sx=float(np.nanmin(aft(g[:,0],g[:,1])))-SHEET-BED
        at=lambda v,y,z:v if not isinstance(v,str) else float(aft([y],[z])[0])-float(v[5:])
        p=np.array([sx,sy,sz]);q=np.array([at(fx,fy,fz),fy,fz])
        # on the hull line the sheet just runs out, there is nothing to turn round
        R.append([p,q,q+(q-p)/np.linalg.norm(q-p)*1.1 if tx is None else np.array([at(tx,ty,tz),ty,tz])])
    R=np.array(R)
    # even rows about 1.2 cm apart along the mean rail, then a rounded draw
    step=np.linalg.norm(np.diff(R,axis=0),axis=2).max(1);u=np.r_[0,np.cumsum(step)]
    q=np.linspace(0,u[-1],int(u[-1]/1.2)+1)
    D=np.stack([[np.interp(q,u,R[:,j,k]) for k in range(3)] for j in range(3)],0).transpose(2,0,1)
    D=_smooth(_smooth(D,2),2)
    # Let the seam edge ride clear of both measured frames: the sheet's inner face keeps BED/2.
    up=D[:,0,2]>160
    for _ in range(8):
        G=np.array([_section(*r) for r in D]);N=_normals(G);I=G-N*(SHEET+BED*.5);need=np.zeros(len(D))
        for j in (0,.25,.5,.75,1,1.5,2,3,4,5,6):
            k=int(j);q=I[:,k]+(I[:,k+1]-I[:,k])*(j-k);v=q[:,0]-aft(q[:,1],q[:,2]);need=np.maximum(need,np.where(np.isfinite(v),v,0)/(1-j/9))
        need=np.where(up,np.clip(need,0,2.),0)
        if need.max()<.05:break
        need=np.max([np.roll(need,k) for k in range(-3,4)],0);need=np.where(up,need,0);D[:,0,0]-=_smooth(need[:,None],2)[:,0]
    return D,aft

def _section(a,f,t):
    """Outer polyline of one station: flat, rolled fold, return."""
    e0,e1=a-f,t-f;l0,l1=np.linalg.norm(e0),np.linalg.norm(e1)
    r=min(1.8,.5*l0,.45*l1);p=f+e0/l0*r;q=f+e1/l1*r
    s=np.linspace(0,1,6)[:,None];arc=(1-s)**2*p+2*s*(1-s)*f+s**2*q
    k=np.linspace(0,1,9)[:-1,None];flat=a+(p-a)*k
    m=np.linspace(0,1,5)[1:,None];return np.vstack([flat,arc,q+(t-q)*m])

def _normals(G):
    du=np.gradient(G,axis=0);dv=np.gradient(G,axis=1)
    n=np.cross(du,dv);n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)
    if n[len(n)//2,3,0]>0:n=-n
    return n

class _Out:
    def __init__(self):self.t=[];self.n=[];self.s=[]
    def grid(self,G,N,slot,flip=False):
        n,m=G.shape[:2];i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij');i=i.ravel();j=j.ravel()
        for q in (((i,j),(i+1,j),(i+1,j+1)),((i,j),(i+1,j+1),(i,j+1))):
            t=np.stack([G[k] for k in q],1);v=None if N is None else np.stack([N[k] for k in q],1)
            f=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ok=np.linalg.norm(f,axis=1)>1e-7;t=t[ok];f=f[ok]
            if v is None:
                f/=np.linalg.norm(f,axis=1,keepdims=True)
                if flip:t=t[:,::-1];f=-f
                v=np.repeat(f[:,None],3,1)
            else:
                v=v[ok];f/=np.linalg.norm(f,axis=1,keepdims=True)
                # one winding for the whole sheet keeps it a closed solid; a stray sliver takes its face normal
                if np.sum(np.einsum('ij,ij->i',f,v.mean(1)))<0:t=t[:,::-1];v=v[:,::-1];f=-f
                b=np.einsum('ij,ij->i',f,v.mean(1))<.2;v[b]=f[b][:,None]
            self.t.append(t);self.n.append(v);self.s+=[slot]*len(t)
    def cap(self,P,out,slot):
        c=P.mean(0)
        for a,b in zip(P,np.roll(P,-1,0)):
            t=np.array([a,b,c]);f=np.cross(b-a,c-a)
            if f@f<1e-14:continue
            if f@out<0:t=t[::-1];f=-f
            self.t.append(t[None]);self.n.append(np.repeat((f/np.linalg.norm(f))[None,None],3,1));self.s.append(slot)
    def tube(self,L,slot):
        """Closed sweep through equal loops L[station][corner], flat sided."""
        L=np.asarray(L);m=L.shape[1]
        c=L.mean(1)
        for j in range(m):
            S=L[:,[j,(j+1)%m]];k=len(S)//2
            f=np.cross(S[min(k+1,len(S)-1),0]-S[max(k-1,0),0],S[k,1]-S[k,0]);self.grid(S,None,slot,f@(S[k].mean(0)-c[k])<0)
        self.cap(L[0],c[0]-c[1],slot);self.cap(L[-1],c[-1]-c[-2],slot)
    def head(self,p,n,slot,r,h,sink=.3,sides=20):
        n=n/np.linalg.norm(n);u=np.cross(n,[0,0,1.]);u/=np.linalg.norm(u);v=np.cross(n,u)
        a=np.arange(sides)*2*np.pi/sides;ring=np.cos(a)[:,None]*u+np.sin(a)[:,None]*v
        self.tube([p-n*sink+ring*r,p+n*(h-.12)+ring*r,p+n*h+ring*(r-.15)],slot)
    def skin(self,name,side):
        t=np.concatenate(self.t);n=np.concatenate(self.n)
        if side<0:t=(t*[1.,-1.,1.])[:,::-1];n=(n*[1.,-1.,1.])[:,::-1]
        w=list(dict.fromkeys(self.s))
        return Skin(name,np.zeros(3),t.reshape(-1,3).copy(),n.copy(),np.arange(len(t)*3).reshape(-1,3),np.array([w.index(x) for x in self.s],dtype=np.int32),w)

def cheek(D):
    G=np.array([_section(*row) for row in D]);N=_normals(G);I=G-N*SHEET
    for i in range(len(G)):                       # inside of a fold tighter than the sheet: one sharp corner
        if (np.einsum('ij,ij->i',np.diff(I[i,6:16],axis=0),np.diff(G[i,6:16],axis=0))<=.02*np.linalg.norm(np.diff(G[i,6:16],axis=0),axis=1)**2).any():
            I[i,8:14]=I[i,8:14].mean(0)
    g=_Out()
    # pressed rim: the seam edge is rolled over instead of left square
    e=G[:,1]-G[:,0];e/=np.linalg.norm(e,axis=1,keepdims=True)
    roll=np.minimum(.32,.6*np.linalg.norm(G[:,1]-G[:,0],axis=1))[:,None]
    O=G.copy();O[:,0]=G[:,0]+e*roll;lip=G[:,0]-N[:,0]*.32
    g.grid(O,N,'primer');g.grid(I,-N,'deep')
    ne=-e;mid=(N[:,0]+ne);mid/=np.linalg.norm(mid,axis=1,keepdims=True)
    g.grid(np.stack([O[:,0],lip],1),np.stack([N[:,0],mid],1),'primer')
    g.grid(np.stack([lip,I[:,0]],1),np.stack([ne,ne],1),'primer')
    k=G[:,-1]-G[:,-2];k/=np.linalg.norm(k,axis=1,keepdims=True)
    g.grid(np.stack([G[:,-1],I[:,-1]],1),np.stack([k,k],1),'primer')
    for i,o in ((0,G[0]-G[1]),(-1,G[-1]-G[-2])):
        P=np.vstack([O[i],I[i][::-1],lip[i][None]]);q=o.mean(0)
        # strip between the two skins, so the folded end stays planar per cell
        C=[(O[i,0],I[i,0],lip[i])]
        for j in range(G.shape[1]-1):C+=[(O[i,j],O[i,j+1],I[i,j+1]),(O[i,j],I[i,j+1],I[i,j])]
        C=np.array(C);f=np.cross(C[:,1]-C[:,0],C[:,2]-C[:,0])
        if np.sum(f@q)<0:C=C[:,::-1]
        for t in C:_one(g,t,'primer')
    return g,G,N

def _one(g,t,slot):
    f=np.cross(t[1]-t[0],t[2]-t[0])
    if f@f<1e-14:return
    g.t.append(t[None]);g.n.append(np.repeat((f/np.linalg.norm(f))[None,None],3,1));g.s.append(slot)

def heads(g,G,N):
    for y,z in FASTENERS:
        F=G[:,:9].reshape(-1,3);i=np.argmin(np.hypot(F[:,1]-y,F[:,2]-z));n=N[:,:9].reshape(-1,3)[i]
        p=F[i]+np.array([0,y-F[i,1],z-F[i,2]]);p[0]-=(n[1]*(y-F[i,1])+n[2]*(z-F[i,2]))/n[0]
        g.head(p,n,'rim',1.75,.16);g.head(p,n,'rail',1.12,.34)
    for s,z in FLANK:
        i=np.argmin(abs(G[:,-1,2]-z));a,b=G[i,-5],G[i,-1];p=a+(b-a)*s;n=N[i,-3]
        g.head(p,n,'rim',1.75,.16);g.head(p,n,'rail',1.12,.34)

def bead(D,G,aft,wall):
    g=_Out();A=G[:,0];T=np.gradient(A,axis=0)
    away=A-G[:,3];away-=T*(np.einsum('ij,ij->i',away,T)/np.einsum('ij,ij->i',T,T))[:,None]
    away[:,0]=0;away/=np.linalg.norm(away,axis=1,keepdims=True);away=_smooth(away,4)
    edge=G[:,0]-_normals(G)[:,0]*SHEET-A;clear=np.maximum(np.einsum('ij,ij->i',edge,away),0)+.08;clear=np.max([np.roll(clear,k) for k in (-1,0,1)],0)
    near=A+away*clear[:,None];far=A+away*np.maximum(REVEAL,clear+.45)[:,None]
    f=np.min([aft(p[:,1],p[:,2]) for p in (near,(near+far)/2,far,far+T*.5,far-T*.5)],0);f=np.where(np.isfinite(f),f,0)
    low=A[:,0]+1.9;bot=np.minimum(low,f-.15);top=np.minimum(A[:,0]+.45,bot-.3)
    # beside the frame flank the bead is as wide as the slot that is really there
    w=np.full(len(A),REVEAL);m=A[:,1]>262.2
    for i in np.flatnonzero(m):
        lim=[wall(x,A[i,2]+dz) for x in np.linspace(A[i,0]+.2,low[i]+.2,7) for dz in (-.6,0,.6)];w[i]=A[i,1]-np.nanmax(lim)-.12
    w=np.clip(np.min([np.roll(w,k) for k in (-1,0,1)],0),clear+.2,REVEAL+.4)
    for i in np.flatnonzero(m):
        far[i]=A[i]+away[i]*w[i]
        s=aft([far[i,1]],[far[i,2]])[0];b=min(low[i],s-.15) if s<low[i] and s<top[i]+.3 else low[i]
        bot[i]=b;top[i]=min(A[i,0]+.45,b-.3)
    top=_smooth(top[:,None],2)[:,0];bot=_smooth(bot[:,None],2)[:,0]
    L=[]
    for i in range(len(A)):
        p=lambda q,x:np.array([x,q[1],q[2]])
        c=far[i]+(near[i]-far[i])*.22;d=near[i]+(far[i]-near[i])*.12
        L.append([p(near[i],bot[i]),p(far[i],bot[i]),p(far[i],top[i]+.14),p(c,top[i]),p(d,top[i]),p(near[i],top[i]+.14)])
    g.tube(L,'toolGrip');return g

def hood_bead(g,G,hood):
    """Between the cheek's outer edge and the hood wall, while they run side by side."""
    L=[]
    for i in range(len(G)):
        p=G[i,10];z=p[2]
        if not 188.5<z<241 or G[i,-1,2]<186:continue
        x0=p[0]+.75;x1=min(x0+1.4,-1154.42)
        if x1-x0<.3:continue
        y=min((v for v in (_first(hood,[x],[z],1)[0] for x in (x0,(x0+x1)/2,x1)) if v==v),default=0.)-.15;e=G[i,9:,1].max()+.06
        if not y-e>.25:continue
        L.append([(x1,e,z),(x1,y,z),(x0+.14,y,z),(x0,y-.15,z),(x0,e+.15,z),(x0+.14,e,z)])
    g.tube(np.array(L),'toolGrip')

def _dark_return(s):
    """ThermalReturn without the wedge plate and its fasteners: the one 'deep' body stays."""
    keep=s.mat==s.slots.index('deep')
    if keep.sum()!=176 or len(s.idx)!=1024:
        if len(s.idx)==176 and keep.all():return s
        raise ValueError(s.name+' changed, resurvey')
    if s.xyz[keep][:,:,2].min()<177.9:raise ValueError(s.name+' return moved')
    return replace(s,idx=s.idx[keep],n=s.n[keep],mat=np.zeros(int(keep.sum()),s.mat.dtype),slots=['deep'])

def fit(base,fixed,still):
    if any(s.name.startswith(('SternCheek_','SternGasket_')) for s in fixed):raise ValueError('already fitted')
    D,aft=design(base,fixed)
    hull=[_near(_tri(next(s for s in base if s.name==HULL),e),[-1165,245,45],[-1136,264.5,160]) for e in (1.,-1.)]
    def wall(x,z):
        """Outermost y of the frame flank at (x,z)."""
        v=[-_first(h*[1,-1,1],[x],[z],1)[0] for h in hull];return np.nanmax(v) if np.isfinite(v).any() else np.nan
    hood=_near(_tri(next(s for s in fixed if s.name==HOOD),1.),[-1160,270,180],[-1090,325,300])
    new=[]
    for side,tag in ((1.,'R'),(-1.,'L')):
        g,G,N=cheek(D);heads(g,G,N);new.append(g.skin('SternCheek_'+tag,side))
        k=bead(D,G,aft,wall);hood_bead(k,G,hood);new.append(k.skin('SternGasket_'+tag,side))
    return list(base),[_dark_return(s) if s.name.removesuffix('_L')==OLD else s for s in fixed]+new,list(still)
