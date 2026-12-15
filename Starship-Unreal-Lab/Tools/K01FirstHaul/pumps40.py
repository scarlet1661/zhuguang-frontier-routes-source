"""ZG-K01-FIRSTHAUL-PUMPS-40 · side equipment of the two power shoulders of K-01.

    from pumps40 import pumps, retained
    new = pumps()                 # list[rib_loft.Skin], pivot 0, ship centimetres
    keep = retained(old_skin)     # bool per triangle of an old skin, True = keep

The shoulder side wall is one flat plane on each side (measured from the flush
K01_SageFrame skin of part_02487/02488):
    N = (0.35183, +-0.93606, 0)   outward,   N.p = 304.1 on the skin
    T = (0.93606, -+0.35183, 0)   along the wall, toward the bow
Wall coordinates used below: t along T, z up, d = N.p - 304.1 (0 on the skin,
negative into the hull). On the skin t = 1.0683*X - 114.3. Nothing new stands
proud of the skin (d <= 0) and nothing leaves the old openings.

Starboard, +Y, pump bay (opening t -1081..-581, z 19..196)
  Removed (see retained): the old double-sided sage sheets with fold lines
  drawn from the pump centre, their dark seam fillers and painted bolt heads.
  Kept: opening frame, dark backing at d -21.4, pump end, ring, lock bar, hinge.
  Shield   jade  Five pressed shields 1.4 thick at d -6, 1.6 apart: A and B
                 forward, C1 over the pump, C2a/C2b beside it. Together they
                 close the bay and wrap the pump end; each lifts straight out.
  Pan      jade  One raised pressed pan on A and on B (stiffness, 1 cm).
  Carrier  web   Edge angle round the bay and hat stringers under every seam,
                 standing on the old backing. This is what the shields bolt to.
  Stud     rail  Quarter-turn studs through the shield edges into the carrier.
  Collar   rim   Two-part cast collar round the pump end, r 42..47.5, open at
                 the bottom where the frame is. It clamps the cut edges of C1,
                 C2a and C2b; undo its six screws first, then the shields.
Port, -Y, boiler bay (same opening; louvres, pipe, box and sill are old, kept)
  SillRail rail  Rail on the front edge of the old sill carrying the four lower
                 pivots; passes blade weight to the sill.
  Pivot    rim   Lower and upper bearing blocks on the leading edge of each
                 louvre (upper ones hang from the old soffit lip). Pin in rail.
  Link     rail  One push rod across the four leading edges with a clevis on
                 each, anchored on the forward return wall: the four blades
                 move together. Pull four clevis pins to free a blade.
  Liner    rim   Three foil-faced insulation pads on the back wall behind the
                 louvres, held by two steel strips (rail). Strips unscrew, pads
                 lift out between the blades.
  Tray     rail  Drip tray along the lower edge under the sill face, closed at
                 the bow end, running aft into the side of the old box.
  Saddle   rail  Strap saddles on the vertical and the horizontal pipe leg, feet
                 on the back wall. Two screws each.
Both sides, small service door (starboard t -507..-394, port t -538..-411,
  z 37..181, panel at d -2)
  Hinge    rim   Two hinges on the forward edge, leaf on the door, pin in rail.
  Latch    rail  Two flush quarter-turn latches on the aft edge. The door swings
                 forward against the airflow side, away from the bay.
Slots as in COWLING-39: jade, web, rail, rim only. No atlas, no decals.
"""
from __future__ import annotations
import math,os,sys
from pathlib import Path
import numpy as np

def _tools():
    here=Path(__file__).resolve()
    for item in [os.environ.get('K01_TOOLS')]+[str(p/'Starship-Unreal-Lab/Tools/K01FirstHaul') for p in here.parents]+[str(here.parent)]:
        if item and (Path(item)/'presswork.py').exists():
            if item not in sys.path:sys.path.insert(0,item)
            return
    raise RuntimeError('set K01_TOOLS to Starship-Unreal-Lab/Tools/K01FirstHaul')
try:
    from presswork import tri_skin
except ImportError:
    _tools()
    from presswork import tri_skin

OFF=304.1
def frame(side):
    """Outward normal and along-wall axis of the shoulder wall; side +1 starboard."""
    return np.array([.35183,.93606*side,0.]),np.array([.93606,-.35183*side,0.])
def wall(points,side):
    """(t, z, d) of ship points on the given side."""
    n,t=frame(side);p=np.asarray(points,'f8')
    return np.stack([p@t,p[...,2],p@n-OFF],-1)

PUMP=(-957.2,67.1)
def top(t):return 184.+(t+604.)*(188.-184.)/(-1000.+604.)
BAY=[(-588.,42.),(-588.,158.),(-604.,184.),(-1000.,188.),(-1074.,125.),(-1074.,34.),(-1064.,23.),(-616.,23.)]
DOOR={1:(-507.,-394.,37.,181.),-1:(-538.,-411.,37.,181.)}   # the two doors do not sit at the same t

def _inside(poly,u,v):
    p=np.asarray(poly);hit=np.zeros(np.shape(u),bool)
    for (x0,y0),(x1,y1) in zip(p,np.roll(p,-1,0)):
        cross=((y0>v)!=(y1>v))&(u<(x1-x0)*(v-y0)/(y1-y0+1e-30)+x0)
        hit^=cross
    return hit

def retained(skin):
    """True for the triangles of an old skin to keep. Only part_02488 loses any:
    the fold-line sheets of the starboard pump bay, by slot and position."""
    keep=np.ones(len(skin.idx),bool)
    if skin.name!='part_02488':return keep
    w=wall(skin.xyz,1);t,z,d=w[...,0],w[...,1],w[...,2]
    ct,cz=t.mean(1),z.mean(1)
    tri=skin.xyz;n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    facing=np.abs(n@frame(1)[0])/np.maximum(1e-12,np.linalg.norm(n,axis=1))
    slot=np.array(skin.slots,dtype=object)[skin.mat]
    window=(ct>-1090.)&(ct<-583.)&(cz>15.)&(cz<196.)
    inner=_inside(BAY,ct,cz)
    far=np.hypot(ct-PUMP[0],cz-PUMP[1])>62.
    sheet=(slot=='K01_SageFrame')&(d.max(1)<-4.)&(d.min(1)>-24.5)&((window&(facing>.9))|inner)
    seam=(slot=='K01_Plenum')&window&far&(d.max(1)>-20.)&(d.min(1)>-28.)&inner
    head=(slot=='K01_CastSlate')&inner&far&(d.max(1)<-4.3)&(d.min(1)>-10.6)
    return ~(sheet|seam|head)

def _ears(p):
    """Triangles of a simple polygon, in the polygon's own turning direction."""
    p=np.asarray(p,'f8');n=len(p)
    area=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])
    s=1. if area>0 else -1.
    idx=list(range(n));out=[]
    def cr(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    guard=0
    while len(idx)>3:
        guard+=1
        if guard>10*n*n:raise ValueError('polygon')
        for k in range(len(idx)):
            i,j,l=idx[k-1],idx[k],idx[(k+1)%len(idx)]
            if s*cr(p[i],p[j],p[l])<=1e-9:continue
            ok=True
            for m in idx:
                if m in (i,j,l):continue
                if s*cr(p[i],p[j],p[m])>=-1e-9 and s*cr(p[j],p[l],p[m])>=-1e-9 and s*cr(p[l],p[i],p[m])>=-1e-9:ok=False;break
            if ok:out.append((i,j,l));idx.pop(k);break
        else:raise ValueError('no ear')
    out.append(tuple(idx))
    return out

def _inset(p,gap):
    p=np.asarray(p,'f8')
    area=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]);s=1. if area>0 else -1.
    a=p-np.roll(p,1,0);b=np.roll(p,-1,0)-p
    na=np.c_[-a[:,1],a[:,0]]*s;nb=np.c_[-b[:,1],b[:,0]]*s
    na/=np.linalg.norm(na,axis=1,keepdims=True);nb/=np.linalg.norm(nb,axis=1,keepdims=True)
    m=na+nb;m/=np.maximum(1e-9,np.linalg.norm(m,axis=1,keepdims=True))
    return p+m*gap/np.maximum(.5,(m*na).sum(1,keepdims=True))

class Kit:
    def __init__(self,name,side):
        self.name=name;self.side=side;self.N,self.T=frame(side)
        self.v=[];self.t=[];self.c=[];self.g=[];self.nv=0;self.ng=0;self.solids=[]
    def pt(self,t,z,d):
        return self.T*t+np.array([0.,0.,z])+self.N*(OFF+d)
    def add(self,v,t,g,slot,label):
        v=np.asarray(v,'f8');t=np.asarray(t);a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
        if np.einsum('ij,ij->',a,np.cross(b,c))<0:t=t[:,::-1]
        self.solids.append((label,sum(len(q) for q in self.t),len(t)))
        self.v.append(v);self.t.append(t+self.nv);self.c+=[slot]*len(t)
        self.g+=[q+self.ng for q in g];self.nv+=len(v);self.ng+=max(g)+1
    def sweep(self,stations,slot,closed=False,groups=None,label=''):
        S=np.asarray(stations,'f8');n,m,_=S.shape
        groups=list(range(m)) if groups is None else list(groups);t=[];g=[]
        for i in range(n if closed else n-1):
            k=(i+1)%n
            for j in range(m):
                a=i*m+j;b=i*m+(j+1)%m;c=k*m+(j+1)%m;e=k*m+j
                t+=[(a,b,c),(a,c,e)];g+=[groups[j]]*2
        if not closed:
            cap=max(groups)+1
            for j in range(1,m-1):
                t.append((0,j+1,j));g.append(cap);z=(n-1)*m;t.append((z,z+j,z+j+1));g.append(cap+1)
        self.add(S.reshape(-1,3),t,g,slot,label)
    def box(self,t0,t1,z0,z1,d0,d1,slot,label=''):
        loop=lambda d:[self.pt(t0,z0,d),self.pt(t1,z0,d),self.pt(t1,z1,d),self.pt(t0,z1,d)]
        self.sweep([loop(d0),loop(d1)],slot,label=label)
    def bar(self,p0,p1,width,d0,d1,slot,label=''):
        a=np.array(p0,'f8');b=np.array(p1,'f8');u=(b-a)/np.linalg.norm(b-a);w=np.array([-u[1],u[0]])*width/2
        loop=lambda d:[self.pt(*(a-w),d),self.pt(*(b-w),d),self.pt(*(b+w),d),self.pt(*(a+w),d)]
        self.sweep([loop(d0),loop(d1)],slot,label=label)
    def plate(self,poly,d0,d1,bevel,slot,label=''):
        """Sheet with outline poly from d0 (back) to d1 (face), broken edge."""
        p=np.asarray(poly,'f8');m=len(p);q=_inset(p,bevel)
        rings=[[self.pt(u,w,d0) for u,w in p],[self.pt(u,w,d1-bevel) for u,w in p],[self.pt(u,w,d1) for u,w in q]]
        e=np.roll(p,-1,0)-p;ang=np.degrees(np.arctan2(e[:,1],e[:,0]));grp=[0]
        for j in range(1,m):
            turn=abs((ang[j]-ang[j-1]+180)%360-180);grp.append(grp[-1]+(turn>25))
        top_=max(grp)+1;t=[];g=[]
        for i in range(2):
            for j in range(m):
                a=i*m+j;b=i*m+(j+1)%m;c=(i+1)*m+(j+1)%m;f=(i+1)*m+j
                t+=[(a,b,c),(a,c,f)];g+=[grp[j]+i*top_]*2
        for i,j,k in _ears(p):t.append((k,j,i));g.append(2*top_)
        for i,j,k in _ears(q):t.append((2*m+i,2*m+j,2*m+k));g.append(2*top_+1)
        self.add(np.array(rings).reshape(-1,3),t,g,slot,label)
    def rod(self,a,b,rad,slot,sides=10,label=''):
        a=np.asarray(a,'f8');b=np.asarray(b,'f8');w=(b-a)/np.linalg.norm(b-a)
        u=np.cross(w,[0.,0.,1.] if abs(w[2])<.9 else [1.,0.,0.]);u/=np.linalg.norm(u);q=np.cross(w,u)
        ring=[(u*math.cos(k*2*math.pi/sides)+q*math.sin(k*2*math.pi/sides))*rad for k in range(sides)]
        self.sweep([[a+r for r in ring],[b+r for r in ring]],slot,groups=[0]*sides,label=label)
    def stud(self,t,z,d0,d1,rad,slot,label='stud',sides=12):
        self.rod(self.pt(t,z,d0),self.pt(t,z,d1),rad,slot,sides,label)
    def ring(self,centre,profile,a0,a1,slot,label='',step=5.):
        """(r,d) loop turned about the wall normal through centre (t,z)."""
        n=max(1,int(math.ceil((a1-a0)/step)))
        self.sweep([[self.pt(centre[0]+r*math.cos(math.radians(a)),centre[1]+r*math.sin(math.radians(a)),d) for r,d in profile]
            for a in np.linspace(a0,a1,n+1)],slot,label=label)
    def strap(self,axis,lo,hi,c0,c1,r0,r1,slot,label=''):
        """Front half of a band round a pipe. axis 't': pipe runs along t at
        (z=c0,d=c1); axis 'z': pipe runs up at (t=c0,d=c1)."""
        st=[]
        for a in np.linspace(-90.,90.,19):
            s,c=math.sin(math.radians(a)),math.cos(math.radians(a));loop=[]
            for u,r in ((lo,r0),(lo,r1),(hi,r1),(hi,r0)):
                loop.append(self.pt(u,c0+r*s,c1+r*c) if axis=='t' else self.pt(c0+r*s,u,c1+r*c))
            st.append(loop)
        self.sweep(st,slot,label=label)
    def skin(self):
        return tri_skin(self.name,np.vstack(self.v),np.vstack(self.t),self.c,self.g)

def _arc(r,a0,a1,n):
    return [(PUMP[0]+r*math.cos(math.radians(a)),PUMP[1]+r*math.sin(math.radians(a))) for a in np.linspace(a0,a1,n)]

def shields():
    """Outlines of the five starboard shields, counter-clockwise in (t,z)."""
    cut=44.5;low=math.degrees(math.asin((23.-PUMP[1])/cut))
    return dict(
        A=[(-616.,23.),(-588.,42.),(-588.,158.),(-604.,184.),(-711.2,top(-711.2)),(-711.2,23.)],
        B=[(-712.8,23.),(-712.8,top(-712.8)),(-835.2,top(-835.2)),(-835.2,23.)],
        C1=[(-836.8,67.9),(-836.8,top(-836.8)),(-1000.,188.),(-1074.,125.),(-1074.,67.9)]+_arc(cut,179.,1.,25),
        C2a=[(-836.8,23.),(-836.8,66.3)]+_arc(cut,-1.,low,13),
        C2b=_arc(cut,-180.-low,-179.,13)+[(-1074.,66.3),(-1074.,34.),(-1064.,23.)])

def pump_bay(k):
    S=shields()
    for name,poly in S.items():k.plate(poly,-7.4,-6.,.5,'jade','shield '+name)
    k.plate([(-600.,34.),(-596.,48.),(-596.,154.),(-610.,176.),(-703.,177.),(-703.,31.),(-620.,31.)],-6.3,-5.,.7,'jade','pan')
    k.plate([(-721.,31.),(-721.,178.),(-827.,179.),(-827.,31.)],-6.3,-5.,.7,'jade','pan')
    # Carrier: edge angle inside the outline, hat stringers under the seams.
    edge=_inset(BAY,1.6)
    for a,b in zip(edge,np.roll(edge,-1,0)):k.bar(a,b,2.4,-29.,-7.2,'web','edge angle')
    for t in (-712.,-836.):k.bar((t,24.),(t,top(t)-1.),5.,-29.,-7.2,'web','stringer')
    k.bar((-838.,67.1),(-911.,67.1),5.,-29.,-7.2,'web','stringer')
    k.bar((-1003.,67.1),(-1073.,67.1),5.,-29.,-7.2,'web','stringer')
    studs=[(-590.8,z) for z in (60.,100.,140.)]+[(t,z) for t in (-708.4,-715.6,-832.4) for z in (40.,85.,130.,172.)]
    studs+=[(-839.6,z) for z in (30.,52.,85.,130.,172.)]+[(-1071.2,z) for z in (42.,58.,80.,112.)]
    studs+=[(t,25.8) for t in (-660.,-774.,-880.,-1030.)]+[(t,top(t)-2.8) for t in (-660.,-774.,-900.,-980.)]
    for t,z in studs:k.stud(t,z,-6.3,-5.5,1.1,'rail')
    # Collar round the pump end, open at the bottom over the frame.
    prof=[(42.,-7.8),(42.,-4.9),(42.8,-4.3),(46.7,-4.3),(47.5,-4.9),(47.5,-7.8)]
    k.ring(PUMP,prof,-58.,89.2,'rim','collar');k.ring(PUMP,prof,90.8,238.,'rim','collar')
    for a in (-40.,10.,60.,120.,170.,220.):
        k.stud(PUMP[0]+44.75*math.cos(math.radians(a)),PUMP[1]+44.75*math.sin(math.radians(a)),-4.5,-3.8,.9,'rail','collar screw',10)

def lead(z,i):
    """t of the leading edge of louvre i (0 aft .. 3 forward) at height z."""
    return .345*z-925.8+71.5*i

def boiler_bay(k):
    k.box(-915.,-588.,46.5,49.5,-9.,-5.,'rail','sill rail')
    for i in range(4):
        lo,hi,mid=lead(49.,i),lead(180.,i),lead(166.,i)
        k.box(lo-3.5,lo+3.5,45.5,52.5,-11.,-3.5,'rim','lower pivot')
        k.box(hi-3.5,hi+3.5,177.,183.,-12.,-4.,'rim','upper pivot')
        k.rod(k.pt(lo,44.,-7.),k.pt(lead(54.,i),54.,-7.),.9,'rail',8,'pivot pin')
        k.rod(k.pt(lead(175.5,i),175.5,-7.5),k.pt(lead(184.,i),184.,-7.5),.9,'rail',8,'pivot pin')
        k.box(mid-1.6,mid+1.6,163.5,168.5,-7.6,-2.3,'rail','clevis')
    k.rod(k.pt(lead(166.,0)-3.,166.,-3.4),k.pt(-585.,166.,-3.4),1.1,'rail',10,'push rod')
    k.box(-589.,-580.4,162.,170.,-7.,-1.6,'rim','rod anchor')
    for a,b in ((-872.,-781.),(-777.,-686.),(-682.,-592.)):k.box(a,b,68.,176.,-59.5,-56.6,'rim','liner pad')
    for z in (96.,146.):k.box(-872.,-592.,z,z+3.,-57.,-55.8,'rail','liner strip')
    # Drip tray: floor, lip, bow end. Aft end runs into the old box.
    k.box(-879.6,-602.,19.6,20.8,-14.5,-1.2,'rail','tray')
    k.box(-879.6,-602.,19.6,25.6,-2.2,-1.2,'rail','tray lip')
    k.box(-603.,-602.,19.6,25.6,-12.,-1.2,'rail','tray end')
    # Pipe saddles: strap over the front, two feet back to the wall.
    k.strap('t',-935.,-929.,136.2,-27.8,22.6,24.2,'rail','saddle')
    for z in (136.2-23.4,136.2+23.4):k.box(-935.,-929.,z-.8,z+.8,-63.2,-27.4,'rail','saddle foot')
    k.strap('z',97.,103.,-1038.5,-27.8,23.,24.6,'rail','saddle')
    for t in (-1038.5-23.8,-1038.5+23.8):k.box(t-.8,t+.8,97.,103.,-63.2,-27.4,'rail','saddle foot')

def door(k):
    t0,t1,z0,z1=DOOR[k.side]
    for z in (62.,156.):
        k.box(t1-9.,t1-1.8,z-4.,z+4.,-2.3,-1.4,'rim','hinge leaf')
        k.rod(k.pt(t1-1.5,z-5.,-1.1),k.pt(t1-1.5,z+5.,-1.1),1.,'rim',10,'hinge barrel')
        k.rod(k.pt(t1-1.5,z-5.8,-1.1),k.pt(t1-1.5,z+5.8,-1.1),.45,'rail',8,'hinge pin')
    for z in (58.,160.):
        k.stud(t0+6.,z,-2.3,-1.3,2.6,'rail','latch',16)
        k.box(t0+4.4,t0+7.6,z-.5,z+.5,-1.5,-.9,'rim','latch slot')

def kits():
    out=[]
    for name,side,make in (('PumpBay_R',1,pump_bay),('BoilerBay_L',-1,boiler_bay),('Door_R',1,door),('Door_L',-1,door)):
        k=Kit('Pumps40_'+name,side);make(k);out.append(k)
    return out

def pumps():
    return [k.skin() for k in kits()]

if __name__=='__main__':
    for s in pumps():print(s.name,len(s.idx),s.slots)
