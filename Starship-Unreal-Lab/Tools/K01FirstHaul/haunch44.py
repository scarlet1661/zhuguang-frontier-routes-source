"""ZG-K01-FIRSTHAUL-HAUNCH-44 · the white drive shoulder of the K-01 (tern).

    from haunch44 import sail
    skin = sail(D('Haunch'), 'tern')     # one Skin, starboard; foils mates it

Same entry and same return as crowns.sail. Ship centimetres, X forward, Y
starboard, Z up. Any kind other than 'tern' is passed to crowns.sail unchanged.
Stations d are measured aft from the boarding datum (x = -d), as in crowns.

What is kept from crowns.sail
  the survey table DATUM and every plan and roof line derived from it, the
  plane of the jade inspection lid, crowns.heatplate (lid, louvre, pan and
  racks, unchanged), the door pocket cut, the underside that follows the arch
  of the hood return 5 cm above its lip, slot names.

What is different, and why
  Straight folds   The three lengthwise blends were smoothsteps, so every fold
                   wandered in an S and the shell read as a cushion. They are
                   linear between named stations now: lid bevel 260..440,
                   roof to engine arch 906..1082, underside lift and skirt
                   rake 1005..1100. Each fold is a straight line between two
                   stations and ends in a knuckle there. Station rounding is
                   5 cm (was 17), bend radii 0.4..2 cm (was up to 3.8).
  Skirt            The outboard edge is a 2.5 cm plate with its own lower
                   edge and inner face, not a rounded corner. Forward it ends
                   2.5 cm below the mounting line as a drip lip. From station
                   1005 it rakes down in one straight line to z 184 at station
                   1100 and runs level to the tail. That is 2 cm below the
                   outer end of the dark hood return (z 186), which the old
                   edge (z 197..203) left in view as a black wedge where the
                   side wall is cut away for the drive.
  No jade tongue   The short outboard return under the corner was painted as a
                   cover (web). It is the inner face of the skirt now, primer.
  Tail end         Stations 1146 and 1156 stand 1.5 and 4.5 cm further out
                   (629.5, 627.5) so the skirt passes outside the end face of
                   the hood return (y 624) with air. This is the only change
                   to the outline.
  End frames       Both end faces are pressed 1.2 / 1.0 cm deep inside a
                   3.5 / 3 cm border, so the shell shows an edge and a panel
                   instead of a slab. The tail panel is divided by an 8 cm
                   upright on the drive axis (y 470): the load path from the
                   crown of the arch to the frame behind it.

Slots: primer shell, rim underside, plus the slots heatplate uses (jade, rail,
well, rim, deep). No web.
"""
import os,sys
from pathlib import Path
try:
    import crowns
except ImportError:
    # Run from the delivery folder: find the main project's tool folder.
    for _p in [os.environ.get('K01_TOOLS')]+[str(p/'Starship-Unreal-Lab/Tools/K01FirstHaul') for p in Path(__file__).resolve().parents]:
        if _p and (Path(_p)/'crowns.py').exists():sys.path.insert(0,_p);break
    else:raise RuntimeError('set K01_TOOLS to Starship-Unreal-Lab/Tools/K01FirstHaul')
    import crowns
from crowns import *

# Lower edge of the hood return (cladding.shroud), y against z in the engine plane.
LIP=np.array([[278,184],[312,186],[350,213],[380,233],[427,247],[484,251],
              [534,245],[579,221],[610,193],[624,187],[668,184]],float)
PROFILE=np.array([[293,322],[350,344],[403,354],[489,354],[533,343],[568,313],[625,264],[645,252]],float)
SKIRT=2.5            # plate thickness of the outboard skirt
RAKE=(1005.,1100.)   # stations between which the skirt and the underside come down
                     # (forward of 1005 the side wall bulges out to the skirt line)
SILL=184.            # lower edge of the skirt aft of RAKE[1]; the hood return ends at 186
BLEND=(906.,1082.)   # roof becomes the engine arch
BEVEL=(260.,440.)    # outboard bevel beside the lid reaches its full slope
Z0=float(np.interp(RAKE[0],[r[0] for r in DATUM],[r[4] for r in DATUM]))-2.5   # drip lip height where the rake starts

def ramp(a,lo,hi):return float(np.clip((a-lo)/(hi-lo),0.,1.))

def rows():
    """DATUM with the tail stood out past the hood return and the two rake
    stations added, so the folds end on a station and not inside a rounding."""
    t=np.array(DATUM,float)
    t[-2,3]=629.5;t[-1,3]=627.5
    add=[[d,*[np.interp(d,t[:,0],t[:,k]) for k in range(1,7)]] for d in RAKE]
    t=np.vstack([t,add]);return t[np.argsort(t[:,0])]

def section(d,i,u,o,q,H,v):
    """Closed section at station d, 18 corners, counted from the inboard foot
    over the roof, down the skirt and back along the underside."""
    f=float(smooth((d-164)/270)*smooth((1134-d)/180))
    o=o-f*10.9;w=o-i
    H=max(min(H-8,369.),v+7+SLOPE*(i-305),q+21+SLOPE*(o-305))
    T=lambda a:yroof(a,H)
    land=min(14.,w*.18);start=i+min(w*.12,11);end=o-land
    yk=np.clip(467.+.317*(d-491.),start+.53*(end-start),end-.2*(end-start))
    yk=max(yk,min(end-11.,470.+.317*(min(d,874.)-491.))) if d>430. else yk
    yk=min(yk,end-.095*w)
    slope=.46*ramp(d,*BEVEL)
    y1=start+.55*(yk-start);y2=.45*yk+.55*end
    roof=np.array([[start,T(start)],[y1,T(y1)],[yk,T(yk)],[y2,T(y2)-.68*slope*(y2-yk)],
                   [end,max(q+20,T(end)-slope*(end-yk))]])
    arch=np.array([[start,0],[394,0],[478,0],[534,0],[end,0]],float)
    for p in arch:p[1]=arch_height(p[0],PROFILE)-max(d-1096,0)*.187
    blend=ramp(d,*BLEND)
    pts=roof+(arch-roof)*blend
    under=blend*np.array([13,44,68,62,24]);rise=ramp(d,*RAKE)
    def fold(t,z):return (t,z+rise*(arch_height(t,LIP)+5.-z))
    zs=max(SILL,min(q-2.5,Z0-(d-RAKE[0])*(Z0-SILL)/(RAKE[1]-RAKE[0])))
    zu=fold(o-SKIRT,q+1)[1]
    zk=max(zs+12.,q+(pts[-1,1]-q)*.4)
    return [(i-4,q+1),(i-4,max(v-11,pts[0,1]-21)),(i,pts[0,1]-9),*map(tuple,pts),
            (o,zk),(o,zs),(o-SKIRT,zs),(o-SKIRT,zu),
            fold(i+.968*w,q+1),fold(i+.91*w,q-2),fold(i+.70*w,q-2+under[3]),
            fold(i+.49*w,q-2+under[2]),fold(i+.23*w,q-2+under[1]),fold(i+.05*w,q-2+under[0])]

COATS=['primer']*11+['rim']*7
RADII=[.8,1.,1.5,2.,1.,1.,1.5,1.5,1.2,.5,.4,.4,.8,1.,1.8,1.8,1.8,.65]

def stations():
    return [[(-d,y,z) for y,z in section(d,*r)] for d,*r in corner(rows(),5)]

def sail(swage,kind):
    if kind!='tern':return crowns.sail(swage,kind)
    sections=stations()
    m=swage.die(sheet(loft('DriveBlank',sections,COATS,rad=RADII)),'primer')
    m-=swage.die(prism(rect(-188.,322.7,-140.,348.4),-3.,275.5),'rim')
    # Jade lid, louvre and pan exactly as in crowns: same plane, same outlines.
    T=align([0,0,yroof(0,369)],[-1,0,0],[0,1,-SLOPE],[0,0,1])
    area=poly([(455,338),(488,326),(858,326),(898,361),(898,555),(862,577),(491,458),(455,424)])
    slot=poly([(617,395),(784,395),(820,417),(820,512),(630,452),(617,433)])
    m=heatplate(m,swage,T,area,slot,620,824,98,425,.18,14)
    # Pressed end frames. w runs out of the shell on both.
    A=align([sections[-1][0][0],0,0],[0,1,0],[0,0,1],[-1,0,0])
    from heatshield import close
    m=close(swage,m,A)
    F=align([sections[0][0][0],0,0],[0,1,0],[0,0,1],[1,0,0])
    m-=swage.die(F(prism(inset(poly([(y,z) for _,y,z in sections[0]]),3.),-1.,1.)),'primer')
    swage.land(m)
    return swage.result()

if __name__=='__main__':
    s=sail(D('Haunch'),'tern');print(s.name,len(s.idx),s.slots,s.p.min(0).round(1),s.p.max(0).round(1))
