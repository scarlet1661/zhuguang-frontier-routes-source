"""ZG-K01-FIRSTHAUL-COWLING-39 · fixed hardware on the outside of the two K-01 drive nozzles.

    from cowling39 import cowls
    skins = cowls()          # list[rib_loft.Skin], accepted by rib_loft.emit()

Ship centimetres, X forward, Y starboard, Z up, in place (pivot 0). Every part is
new and fixed. Nothing old is edited or covered inside the throat: all new
surfaces lie outside the old outer contour and forward of the bell lip.

Old parts used as the load-bearing core (measured from rib_loft.engine() and
HARD 02515/02516; check39.py re-measures them):
  barrel   part_02511/12  r146 from x-1126 to -1158, land r150.5 x-1161..-1176,
                          cone to r116 at x-1198, neck r116 to x-1204
  bell     part_02515/16  outside r108 at x-1196 rising to r116 at x-1240
  axis     y = +-470, z = 78

Angles are about the nozzle axis on the starboard unit: 0 = outboard, 90 = up,
180 = inboard. The port unit is the mirror image.

Slots: rail = bare steel that carries load, rim = dark cast fittings,
web = painted sheet covers, deep = coated heat-shield shingles (not metal
finish), ochre = the one release mark. No atlas.

What each surface is for, how it goes on and which way it comes off:

  Land      rail  Half rings bolted round the barrel against the old dark
                  bulkhead plate. Seat for the cover fronts. Fixed; the halves
                  split at 30/210 and lift off radially.
  Longeron  rail  Four axial rails on the barrel from the land to the clamp, at
                  -58, 30, 120 and 210. They carry the covers and pass nozzle
                  side load forward. Fixed; unbolt and lift radially.
  Cover     web   Three sheet covers between the longerons (not the lower
                  inboard quarter, where the hull fairing closes on the barrel).
                  They keep hand and hose off the hot barrel and stand 1.3 cm
                  clear of it. Six quarter-turn studs each (rail), then lift
                  straight out radially.
  Clamp     rail  Two-half band clamp seated on the old r150.5 land. It is the
                  joint that holds the nozzle group on the barrel. Latch at 30
                  (outboard, reachable from the apron): slacken the T-bolt, swing
                  it out, open the halves on the hinge at 210, lift radially.
  Latch     rim   Cast lugs on the clamp ends, T-bolt and nut in rail. Ochre tab
                  marks the one fastener that releases the nozzle group.
  Hinge     rim   Three knuckles and a pin at 210. The pin draws out aft.
  Shingle   deep  Twelve separate heat-shield shingles over the old bronze cone,
                  1.5 cm off it, each with one pressed rib (stiffness when hot).
                  Gaps of 2.8 degrees let each grow on its own; the old cone
                  shows through them. Front foot sits on the cone under the
                  clamp's aft flange, tail is trapped by the keeper. Take the
                  keeper off, then each slides out aft.
  Keeper    rail  Two-half ring on the neck that traps the shingle tails, one
                  screw per shingle. Splits at 30/210, lifts radially.
  Hoop      rim   Stiffening hoop outside the bell just forward of the lip:
                  keeps the lip round when hot. It does not reach the lip edge.
  Stay      rim   Eight hat-section stays on the outside of the bell from the
                  neck chamfer to the hoop. They carry hoop load to the neck. Riveted
                  to the bell; removed only with the bell.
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
        k.turn([(-1135.6,147.3),(-1135.6,148.3),(-1136.,148.6),(-1156.1,148.6),(-1156.5,148.3),(-1156.5,147.3)],
            a+lip,b-lip,'web','cover')
        seat=math.degrees(2.9/148.)
        for edge in (a+seat,b-seat):
            for x in (-1139.5,-1146.,-1152.5):k.stud(x,148.6,edge,.9,.35,'rail')

def clamp(k):
    band=[(-1157.2,145.7),(-1157.2,149.2),(-1160.2,152.3),(-1163.,153.5),(-1174.,153.5),(-1176.8,152.3),(-1179.8,149.2),(-1179.8,144.2)]
    a,b=JOINTS
    k.turn(band,a+.3,b-.3,'rail','clamp')
    k.turn(band,b+.3,a+360.-.3,'rail','clamp')
    # Latch at the outboard joint: a cast lug on each half, T-bolt across.
    for h in (-1.,1.):
        k.turn(box(-1164.,-1173.,152.6,156.),a+h*1.9-1.55,a+h*1.9+1.55,'rim','lug')
    k.rod(at(-1168.5,154.3,a-4.6),at(-1168.5,154.3,a+4.6),.9,'rail',10,'tbolt')
    k.rod(at(-1168.5,154.3,a+3.5),at(-1168.5,154.3,a+4.3),1.5,'rail',6,'nut')
    k.rod(at(-1165.5,154.3,a-3.9),at(-1171.5,154.3,a-3.9),1.2,'rail',10,'trunnion')
    k.turn(box(-1166.5,-1170.5,155.8,156.4),a+1.1,a+2.7,'ochre','release mark')
    # Hinge at the inboard joint: leaves, three knuckles, pin drawn out aft.
    k.turn(box(-1161.8,-1166.2,152.6,154.4),b+.25,b+3.,'rim','leaf')
    k.turn(box(-1170.8,-1175.2,152.6,154.4),b+.25,b+3.,'rim','leaf')
    k.turn(box(-1166.4,-1170.6,152.6,154.4),b-3.,b-.25,'rim','leaf')
    for x0,x1 in ((-1162.,-1166.),(-1166.6,-1170.4),(-1171.,-1175.)):
        k.rod(at(x0,154.2,b),at(x1,154.2,b),1.5,'rim',10,'knuckle')
    k.rod(at(-1161.4,154.2,b),at(-1176.2,154.2,b),.8,'rail',8,'pin')

def shingles(k):
    x0,x1=-1180.4,-1198.
    for i in range(12):
        c=15.+30.*i;a,b=c-13.6,c+13.6
        k.turn([(x0,cone(x0)+1.5),(x0,cone(x0)+2.4),(x1,cone(x1)+2.4),(x1,cone(x1)+1.5)],a,b,'deep','shingle')
        k.turn(box(-1197.6,-1201.4,117.4,118.4),a+.15,b-.15,'deep','shingle tail')
        k.turn([(x0-.15,cone(x0-.15)-.4),(x0-.15,cone(x0-.15)+1.9),(x0-1.,cone(x0-1.)+1.9),(x0-1.,cone(x0-1.)-.4)],a+.15,b-.15,'deep','shingle foot')
        r0,r1=-1183.5,-1195.5
        k.turn([(r0,cone(r0)+2.2),(r0-.5,cone(r0-.5)+3.),(r1+.5,cone(r1+.5)+3.),(r1,cone(r1)+2.2)],c-3.2,c+3.2,'deep','rib')

def keeper(k):
    ring=[(-1200.4,115.7),(-1200.4,119.),(-1201.,119.6),(-1203.4,119.6),(-1204.,119.),(-1204.,115.7)]
    a,b=JOINTS
    k.turn(ring,a+.3,b-.3,'rail','keeper')
    k.turn(ring,b+.3,a+360.-.3,'rail','keeper')
    for i in range(12):k.stud(-1202.2,119.6,15.+30.*i,.7,.3,'rim','screw')

def bell_frame(k):
    b=lambda x:float(bell(x))
    k.turn([(-1234.5,b(-1234.5)-.4),(-1234.5,b(-1234.5)+1.3),(-1235.5,b(-1235.5)+2.),(-1238.4,b(-1238.4)+2.),(-1239.4,b(-1239.4)+1.2),(-1239.4,b(-1239.4)-.4)],
        0.,360.,'rim','hoop')
    for i in range(8):
        c=22.5+45.*i;w=math.degrees(1.6/113.)
        for u,v in ((-1205.6,-1210.),(-1210.,-1224.),(-1224.,-1235.2)):
            k.turn([(u,b(u)-.4),(u,b(u)+1.5),(v,b(v)+1.5),(v,b(v)-.4)],c-w,c+w,'rim','stay')

GROUPS=(('BarrelCover',barrel_cover),('Clamp',clamp),('Shingles',shingles),('Keeper',keeper),('BellFrame',bell_frame))

def kits():
    out=[]
    for name,make in GROUPS:
        k=Kit('Cowling39_'+name);make(k);out.append(k)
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
