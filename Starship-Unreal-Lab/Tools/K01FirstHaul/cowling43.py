"""ZG-K01-FIRSTHAUL-COWLING-43 · fixed hardware round the two K-01 drive nozzles.

    from cowling43 import cowls
    skins = cowls()          # list[rib_loft.Skin], accepted by rib_loft.emit()

Replaces cowling42 completely: same entry, same Skin type, same datums (ship
centimetres, pivot 0, nozzle axis y = +-470, z = 78). Angles are about the
nozzle axis on the starboard unit: 0 outboard, 90 up, 180 inboard. The port
unit is the mirror image.

What changed against cowling42
  Gone        the coned heat sheet, its rolled rim, the two seat rings on the
              barrel and the three spring clips. The sheet stood 8 cm forward
              of the hood return and ran down to the barrel, so from aft it
              read as a second and third dark step with two cut ends in mid
              air, and it closed the air space round the barrel.
  CastReturn  deep   ONE cast return per nozzle, 36..144 degrees. A flat
              plate whose aft face lies in the plane of the hood's own dark
              return (x -1154.3), so hood return and casting read as one face
              with one 0.8 cm reveal between them. Its outer edge follows the
              arch and turns 7.8 cm forward inside it (the lap that carries it
              on the hood); its inner edge is a pressed bead at r 157.4,
              1.2 cm proud. Both ends are closed by a full-depth cast rib.
              Nothing of it comes nearer the axis than r 157.4: the original
              space between barrel (r 146), clamp (r 156.4) and hood is open
              again all the way round.
  Post        rim    Three bearing posts on the barrel (38, 90, 142 degrees),
              3.2 degrees wide. The casting sits on them and is bolted to
              their upstands from aft, two bolts each (rail). The end posts
              stand 2 degrees inside the end ribs: the ends land, they do not
              hang.
  Arch bolt   rail   Five bolts through the lap into the inner face of the
              hood return, reached from inside the arch.
  Cover       web    Barrel covers end at x -1149.5 to leave the posts their
              ground. Land, longerons, clamp, latch, hinge and the bronze lip
              ring are as in cowling42.

Removal: 6 post bolts from aft, 5 arch bolts from inside the arch, then draw
the casting 8 cm straight aft. It passes the clamp with 1.0 cm and the bell
with 41 cm. No strip covers any joint, no lettering, no lamps.

Slots: rail bare steel, rim dark cast fittings, web painted covers, deep
coated casting, bronze turned ring, ochre the one release mark.
"""
from __future__ import annotations
import math,os,sys
from pathlib import Path
from dataclasses import replace
import numpy as np

def _tools():
    here=Path(__file__).resolve()
    seen=[os.environ.get('K01_TOOLS')]+[str(p/'Starship-Unreal-Lab/Tools/K01FirstHaul') for p in here.parents]+[str(here.parent)]
    for item in seen:
        if item and (Path(item)/'presswork.py').exists():
            if item not in sys.path:sys.path.insert(0,item)
            return
    raise RuntimeError('set K01_TOOLS to Starship-Unreal-Lab/Tools/K01FirstHaul')
try:
    from presswork import tri_skin
except ImportError:
    _tools()
    from presswork import tri_skin

AY,AZ=470.,78.
STEP=360./192
CORE=[(-1206.,110.),(-1204.,116.),(-1198.,116.),(-1179.,146.),(-1176.,150.5),(-1161.,150.5),(-1158.,146.),(-1126.,146.)]
BELL=[(-1243.,113.),(-1242.8,114.2),(-1242.2,115.2),(-1241.2,115.8),(-1240.,116.),(-1236.,115.),(-1224.,113.),(-1210.,111.5),(-1202.,110.5),(-1196.,108.)]
JOINTS=(30.,210.)
RAILS=(-58.,30.,120.,210.)
# Inner edge of the dark hood return, (y-470, z-78) on the starboard unit, outboard to inboard.
ARCH=[(154.,108.),(140.,114.),(109.,142.),(64.,166.),(14.,172.),(-43.,168.),(-90.,154.),(-120.,134.),(-158.,107.)]
REVEAL=.8;SPAN=(36.,144.)
def arch(deg):
    """Radius of the arch inner edge along the ray at this angle."""
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    for (a0,b0),(a1,b1) in zip(ARCH,ARCH[1:]):
        den=c*(b1-b0)-s*(a1-a0)
        if abs(den)<1e-12:continue
        r=(a0*(b1-b0)-b0*(a1-a0))/den;u=(a0*s-b0*c)/den
        if r>0 and -1e-9<=u<=1+1e-9:return r
    raise ValueError('no arch at %s'%deg)

def core(x):return np.interp(x,*zip(*CORE),left=0.,right=146.)
def bell(x):return np.interp(x,*zip(*BELL),left=0.,right=0.)
def old(x):
    """Old outer radius at station x."""
    return np.maximum(core(x),bell(x))
def cone(x):return float(core(min(max(x,-1198.),-1179.)))

def at(x,r,deg):
    a=math.radians(deg)
    return np.array([x,AY+r*math.cos(a),AZ+r*math.sin(a)])

class Kit:
    def __init__(self,name):
        self.name=name;self.v=[];self.t=[];self.c=[];self.g=[];self.nv=0;self.ng=0;self.solids=[]
    def sweep(self,stations,slot,closed=False,groups=None,label=''):
        """Closed solid through equal convex loops. One smoothing group per
        loop edge unless groups says otherwise; caps are flat."""
        S=np.asarray(stations,dtype='f8');n,m,_=S.shape
        groups=list(range(m)) if groups is None else list(groups)
        t=[];g=[]
        for i in range(n if closed else n-1):
            k=(i+1)%n
            for j in range(m):
                a=i*m+j;b=i*m+(j+1)%m;c=k*m+(j+1)%m;d=k*m+j
                t+=[(a,b,c),(a,c,d)];g+=[groups[j]]*2
        if not closed:
            top=max(groups)+1
            for j in range(1,m-1):
                t.append((0,j+1,j));g.append(top)
                z=(n-1)*m;t.append((z,z+j,z+j+1));g.append(top+1)
        v=S.reshape(-1,3);t=np.array(t);a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
        if np.einsum('ij,ij->',a,np.cross(b,c))<0:t=t[:,::-1]
        self.solids.append((label or slot,len(self.t) and sum(len(q) for q in self.t),len(t)))
        self.v.append(v);self.t.append(t+self.nv);self.c+=[slot]*len(t)
        self.g+=[q+self.ng for q in g];self.nv+=len(v);self.ng+=max(g)+1
    def turn(self,profile,a0,a1,slot,label=''):
        """Profile (x,r) loop turned about the nozzle axis from a0 to a1 degrees."""
        full=a1-a0>=360.-1e-9
        n=max(1,int(math.ceil((a1-a0)/STEP-1e-9)))
        angles=np.linspace(a0,a1,n+1)[:n if full else n+1]
        self.sweep([[at(x,r,a) for x,r in profile] for a in angles],slot,full,label=label)
    def rod(self,a,b,rad,slot,sides=10,label=''):
        a=np.asarray(a,'f8');b=np.asarray(b,'f8');w=(b-a)/np.linalg.norm(b-a)
        u=np.cross(w,[0.,0.,1.] if abs(w[2])<.9 else [1.,0.,0.]);u/=np.linalg.norm(u);q=np.cross(w,u)
        ring=[u*math.cos(k*2*math.pi/sides)*rad+q*math.sin(k*2*math.pi/sides)*rad for k in range(sides)]
        self.sweep([[a+p for p in ring],[b+p for p in ring]],slot,groups=[0]*sides,label=label)
    def stud(self,x,r,deg,rad,proud,slot,label='stud'):
        self.rod(at(x,r-.25,deg),at(x,r+proud,deg),rad,slot,10,label)
    def skin(self):
        return tri_skin(self.name,np.vstack(self.v),np.vstack(self.t),self.c,self.g)

def box(x0,x1,r0,r1):return [(x0,r0),(x0,r1),(x1,r1),(x1,r0)]

def barrel_cover(k):
    # Land against the old bulkhead plate, in two halves.
    land=[(-1129.7,145.7),(-1129.7,149.5),(-1133.9,149.5),(-1134.6,148.8),(-1134.6,145.7)]
    k.turn(land,RAILS[0]-1.,JOINTS[0]-.2,'rail','land')
    k.turn(land,JOINTS[0]+.2,RAILS[3]+1.5,'rail','land')
    half=math.degrees(4./146.)          # longeron half width 4 cm
    lip=math.degrees(1.8/147.)          # covers stop 1.8 cm short of the rail centre
    for a in RAILS:
        k.turn(box(-1134.2,-1157.6,145.7,147.6),a-half,a+half,'rail','longeron')
    for a,b in zip(RAILS,RAILS[1:]):
        k.turn([(-1135.6,147.3),(-1135.6,148.3),(-1136.,148.6),(-1149.1,148.6),(-1149.5,148.3),(-1149.5,147.3)],
            a+lip,b-lip,'web','cover')
        seat=math.degrees(2.9/148.)
        for edge in (a+seat,b-seat):
            for x in (-1139.,-1142.8,-1146.6):k.stud(x,148.6,edge,.9,.35,'rail')

def clamp(k):
    band=[(-1157.2,145.7),(-1157.2,149.2),(-1160.2,152.3),(-1163.,153.5),(-1174.,153.5),(-1176.8,152.3),(-1179.8,149.2),(-1179.8,144.2)]
    a,b=JOINTS
    k.turn(band,a+.3,b-.3,'rail','clamp')
    k.turn(band,b+.3,a+360.-.3,'rail','clamp')
    for h in (-1.,1.):
        k.turn(box(-1164.,-1173.,152.6,156.),a+h*1.9-1.55,a+h*1.9+1.55,'rim','lug')
    k.rod(at(-1168.5,154.3,a-4.6),at(-1168.5,154.3,a+4.6),.9,'rail',10,'tbolt')
    k.rod(at(-1168.5,154.3,a+3.5),at(-1168.5,154.3,a+4.3),1.5,'rail',6,'nut')
    k.rod(at(-1165.5,154.3,a-3.9),at(-1171.5,154.3,a-3.9),1.2,'rail',10,'trunnion')
    k.turn(box(-1166.5,-1170.5,155.8,156.4),a+1.1,a+2.7,'ochre','release mark')
    k.turn(box(-1161.8,-1166.2,152.6,154.4),b+.25,b+3.,'rim','leaf')
    k.turn(box(-1170.8,-1175.2,152.6,154.4),b+.25,b+3.,'rim','leaf')
    k.turn(box(-1166.4,-1170.6,152.6,154.4),b-3.,b-.25,'rim','leaf')
    for x0,x1 in ((-1162.,-1166.),(-1166.6,-1170.4),(-1171.,-1175.)):
        k.rod(at(x0,154.2,b),at(x1,154.2,b),1.5,'rim',10,'knuckle')
    k.rod(at(-1161.4,154.2,b),at(-1176.2,154.2,b),.8,'rail',8,'pin')

X_FACE,X_FRONT,X_LAP=-1154.3,-1152.9,-1146.5
R_IN=157.4
POSTS=(38.,90.,142.);BOLTS=(50.,70.,90.,110.,130.)
def outer(q):
    """Outer radius of the casting: the arch less the reveal."""
    return arch(q)-REVEAL
def _stations(a,b):
    """Sample angles, with every corner of the arch as a station."""
    corners=[math.degrees(math.atan2(v,u)) for u,v in ARCH]
    q=list(np.linspace(a,b,int(round((b-a)/STEP*2))+1))+[c for c in corners if a<c<b]
    return sorted(set(round(x,6) for x in q))
def cast_return(k):
    a,b=SPAN;e=1.2
    plate=[];bead=[];lap=[]
    for q in _stations(a+.3,b-.3):
        ro=outer(q)
        plate.append([at(X_FACE,R_IN+1.,q),at(X_FACE,ro-.7,q),at(X_FRONT,ro-.7,q),at(X_FRONT,R_IN+1.,q)])
        bead.append([at(X_FACE-1.2,R_IN,q),at(X_FACE-1.2,R_IN+1.8,q),at(X_FACE-.5,R_IN+2.6,q),at(X_FRONT+.3,R_IN+2.6,q),at(X_FRONT+.3,R_IN,q)])
        lap.append([at(X_FACE-.5,ro-1.3,q),at(X_FACE-.5,ro,q),at(X_LAP,ro,q),at(X_LAP,ro-1.3,q)])
    k.sweep(plate,'deep',label='plate');k.sweep(bead,'deep',label='bead');k.sweep(lap,'deep',label='lap')
    for q0,q1 in ((a,a+e),(b-e,b)):
        k.sweep([[at(X_FACE-1.2,R_IN,q),at(X_FACE-1.2,outer(q),q),at(X_LAP,outer(q),q),at(X_LAP,R_IN,q)] for q in (q0,(q0+q1)/2,q1)],'deep',label='end rib')
    for q in BOLTS:
        r=outer(q)-1.3
        k.rod(at(X_LAP+3.,r-.7,q),at(X_LAP+3.,r+.1,q),1.,'rail',8,'arch bolt')
    w=1.6
    for q in POSTS:
        k.turn(box(-1153.2,-1156.8,145.7,R_IN+.3),q-w,q+w,'rim','post')
        k.turn(box(-1150.6,-1153.4,146.2,164.5),q-w,q+w,'rim','post upstand')
        for h in (-.9,.9):
            k.rod(at(X_FACE-.7,162.3,q+h),at(X_FACE+.1,162.3,q+h),.9,'rail',10,'post bolt')
def lip_ring(k):
    b=lambda x:float(bell(x))
    prof=[(-1233.,-.4),(-1233.,1.),(-1234.2,1.9),(-1236.,1.9),(-1236.5,1.3),(-1237.5,1.3),(-1238.,1.9),(-1239.6,1.9),(-1240.4,1.1),(-1240.4,-.4)]
    k.turn([(x,b(x)+h) for x,h in prof],0.,360.,'bronze','lip ring')

GROUPS=(('BarrelCover',barrel_cover),('Clamp',clamp),('CastReturn',cast_return),('LipRing',lip_ring))

def kits():
    out=[]
    for name,make in GROUPS:
        k=Kit('Cowling43_'+name);make(k);out.append(k)
    return out

def mirrored(s):
    return replace(s,name=s.name+'_L',p=s.p*[1,-1,1],n=s.n[:,::-1,:]*[1,-1,1],idx=s.idx[:,::-1])

def cowls():
    out=[]
    for k in kits():
        s=k.skin()
        out+=[replace(s,name=s.name+'_R'),mirrored(s)]
    return out

if __name__=='__main__':
    for s in cowls():print(s.name,len(s.idx),s.slots)
