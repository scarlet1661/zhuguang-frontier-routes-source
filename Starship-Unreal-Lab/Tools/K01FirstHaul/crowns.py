"""Structural upper hull. X forward. Dimensions from the active cockpit/hold ship.
One bed for both drive lines. All access lids, returns, sockets and fins are
manufactured inside their own seated pockets, not a stack of trim decals.
"""
from press_die import *
from rib_loft import frames,stays,stand
from itertools import chain
def panel_cut(m,station,T,area,coats=('primer','web'),*,depth=5.2,edge=1.65,lip=.75,hinges=(),latches=(),notch=None):
    # A reveal has a floor and a return, with real fastener recesses.
    # Plane datum at zero. A formed perimeter consumes the specified width.
    die=station.die
    m=m-die(T(prism(area,-depth,4.)),'deep')
    rail=inset(area,edge)
    deck=inset(rail,lip)
    layer=die(T(prism(rail-deck,-depth,-.55)),coats[1])
    hatch=die(T(prism(deck,-depth,-.24)),coats[0])
    if notch is not None:
        cut=die(T(prism(notch,-depth+.7,2.)),'rim')
        hatch=hatch-cut
    for pt in hinges:
        x,y=pt
        hatch=hatch-die(T(prism(rect(x-2,y-5,x+2,y+5,1),-2,1)),'rim')
        station.land(T(prism(rect(x-1.65,y-4.5,x+1.65,y+4.5,.63),-2,-.48)),'rail')
    for x,y in latches:
        hatch=hatch-die(T(prism(disc(x,y,1.57,18),-2.,1.2)),'deep')
        alloy=die(T(prism(disc(x,y,1.26,18),-2.,-.56)),'rail')
        station.land(alloy-die(T(prism(disc(x,y,.54,6),-1.28,.4)),'well'))
    station.land(layer);station.land(hatch)
    return m

def heatplate(m,station,T,border,region,front,back,limit,y0,run,pitch):
    """A drawn back pan holds a pipe comb; structural webs are continuous
    across the service bay. Pass the lip through the same tangent frame."""
    die=station.die
    m=m-die(T(prism(border,-5,4)),'deep')
    inset1=inset(border,1.62)
    m=m-die(T(prism(region,-16,-3)),'rim')
    plate=die(T(prism(inset1,-4.99,-.34)),'jade')
    m2=plate-die(T(prism(region,-7,2)),'rim')
    # A narrow band is a rolled edge, not a painted warning.
    collar=inset(region,.93)
    insert=inset(collar,2.15)
    station.land(T(prism(collar-insert,-15.98,-.85)),'rail')
    station.land(T(prism(insert,-15.98,-13.7)),'well')
    area=inset(insert,.75)
    # Inside the exchanger are paired, sloping fins with a deep throat.
    # Each one is fastened to both sides, leaving the backside open.
    k=0
    for x in np.arange(front,back-pitch*.6,pitch):
        y=y0+(x-front)*run
        ledge=area^poly([(x,y-limit),(x+pitch*.53,y-limit),(x+pitch*.53,y+limit),(x,y+limit)])
        if ledge.area()<85:continue
        g=prism(ledge,0,2.3)
        moved=g.transform([[1,0,0,0],[0,1,0,0],[.72,0,1,-12.55-.72*x]])
        # Ends reach the inner walls of the cassette. The back vanes
        # seat on two longitudinal racks.
        station.land(T(moved),'rim' if k%6 else 'rail')
        k+=1
    for s in [-1,1]:
        e=y0+s*limit*.43
        v=e+(back-front)*run
        rail=area^poly([(front-12,e-12*run-2),(back+8,v+8*run-2),(back+8,v+8*run+2),(front-12,e-12*run+2)])
        if not rail.is_empty():station.land(T(prism(rail,-13.7,-7.5)),'deep')
    station.land(m2)
    return m

# Longitudinal stations survey the top of the original hard service panels.
# d is measured from the boarding datum toward the drives. The low seam sits
# above the port heat return and starboard throttle valve. Min. seam Z = 236.
# d, foot, lower rail, outer, mounting Z, rise above pressure deck, inner knee.
DATUM=[
[164,331,357,368,247,316,311],
[177,329,368,382,246,336,319],
[216,328,399,422,245,351,326],
[325,325,445,465,244,375,330],
[426,302,486,505,244,391,340],
[516,291,520,542,244,391,350],
[724,286,598,623,245,391,358],
[838,282,640,658,245,391,357],
[906,291,655,667,245,391,352],
[960,308,650,661,244,385,346],
[1026,309,641,653,241,378,341],
[1082,307,634,645,233,369,326],
[1124,298,625,635,224,364,300],
[1146,296,618,628,220,359,279],
[1156,298,616,623,222,354,268]]
SLOPE=.185
def yroof(y,z):return z-SLOPE*(y-305.)
def arch_height(t,profile):
    return np.interp(t,profile[:,0],profile[:,1])

def sail(swage,kind):
    slim=kind=='tern'
    sections=[]
    for d,i,u,o,q,H,v in corner(DATUM,17):
        # The door-side landing ends before the boarding gutter.
        f=float(smooth((d-164)/270)*smooth((1134-d)/180))
        if slim:
            # A common machined fold from the door to the engine arch.
            # The aft transverse knuckle follows the driver barrel; at the
            # shoulder it disappears into a plane sloping down to the service bay.
            o-=f*10.9
            w=o-i
            H=max(min(H-8,369.),v+7+SLOPE*(i-305),q+21+SLOPE*(o-305))
            blend=smooth((d-885)/174)
            T= lambda a:yroof(a,H)
            # The outboard return is set by the same diagonal as the
            # inspection lid. Continue beyond it to meet the lower cheek
            # rather than letting the slope of the lid dictate beam height.
            land=min(14.,w*.18)
            z0=T(i)
            start=i+min(w*.12,11)
            end=o-land
            yk=np.clip(467.+.317*(d-491.),start+.53*(end-start),end-.2*(end-start))
            # Flanged cover seat extends to y=577 near x=-862.
            yk=max(yk,min(end-11.,470.+.317*(min(d,874.)-491.))) if d>430. else yk
            yk=min(yk,end-.095*w)
            slope=.46*smooth((d-260.)/198.)
            y1=start+.55*(yk-start)
            y2=.45*yk+.55*end
            roof=np.array([[start,T(start)],[y1,T(y1)],[yk,T(yk)],
                [y2,T(y2)-.68*slope*(y2-yk)],
                [end,max(q+20,T(end)-slope*(end-yk))]])
            # Back roof line; high point on the engine axis, underside
            # clears the thrust ring by construction along the full arch.
            profile=np.array([[293,322],[350,344],[403,354],[489,354],
                              [533,343],[568,313],[625,264],[645,252]],float)
            arch=np.array([[start,0],[394,0],[478,0],[534,0],[end,0]])
            for p in arch:
                p[1]=arch_height(p[0],profile)-max(d-1096,0)*.187
            pts=roof+(arch-roof)*blend
            # Fold the skin back along the pressure arch. This face is
            # continuous from the shoulder into the tail apron. Landing
            # follows the bore, including the short outboard return.
            under=blend*np.array([13,44,68,62,24])
            rise=float(smooth((d-971)/180))
            lip=np.array([[278,184],[312,186],[350,213],[380,233],[427,247],
                   [484,251],[534,245],[579,221],[610,193],[624,187],[668,184]])
            def fold(t,z):
                return (t,z+rise*(arch_height(t,lip)+5.-z))
            a=fold(o-3,q+1)[1]
            yz=[(i-4,q+1),(i-4,max(v-11,pts[0,1]-21)),
                (i,pts[0,1]-9),*pts,
                (o-1,max(a+15,q+(pts[-1,1]-q)*.4)),(o,a+7),
                fold(i+.968*w,q+1),fold(i+.91*w,q-2),fold(i+.70*w,q-2+under[3]),
                fold(i+.49*w,q-2+under[2]),fold(i+.23*w,q-2+under[1]),fold(i+.05*w,q-2+under[0])]
        else:
            # A saddle either side of the exposed inspection spine.
            # Shoulders have actual depth above the compressor bed.
            o+=28*f
            w=o-i
            c=324+138*f
            c=max(v+23,H+42*f)
            a=i+min(w*.255,92.)
            y=min(o-11,i+.71*w)
            b=min(o-7,y+17)
            z0=min(c-8,max(v+8,c-76*f-9))
            yz=[(i-5,v-30),(i-5,v+1),(i,z0),(a,c),(y,c),(b,c-10),
             (o,q+48-18*(1-f)),(o-4,q+9),(u,q),(i,q-6)]
        sections.append([(-d,j,h) for j,h in yz])
    paints=['primer']*10+['web','rim','rim','rim','rim','rim'] if slim else ['primer']*10
    blank=loft('DriveBlank',sections,paints,rad=[.8,1,2,3.8,2,2,3,3,2.8,1.4,.65,1.,1.8,1.8,1.8,.65] if slim else [1,1,2,4,3,4,2,1,1,1])
    m=swage.die(sheet(blank),'primer')
    if slim:
        m-=swage.die(prism(rect(-188.,322.7,-140.,348.4),-3.,275.5),'web')
        # The inset is expressed on the large flat along the drive frame.
        T=align([0,0,yroof(0,369)],[-1,0,0],[0,1,-SLOPE],[0,0,1])
        area=poly([(455,338),(488,326),(858,326),(898,361),(898,555),
            (862,577),(491,458),(455,424)])
        slot=poly([(617,395),(784,395),(820,417),(820,512),(630,452),(617,433)])
        m=heatplate(m,swage,T,area,slot,620,824,98,425,.18,14)
    else:
        T=align([0,0,459],[-1,0,0],[0,1,0],[0,0,1])
        area=poly([(523,379),(898,390),(898,499),(865,528),(539,456),(497,431),(497,399)])
        slot=poly([(619,406),(849,412),(855,421),(855,504),(632,451),(619,440)])
        m=heatplate(m,swage,T,area,slot,620,856,85,427,.13,12)
    swage.land(m)
    return swage.result()
def bridge(kind):
    # A nonmoving backbone ties the two aft bulkheads and stops short
    # of the paired vents, after heat sink, and RCS.
    slim=kind=='tern'
    station=D('RoofBeam')
    z=389.5 if slim else 392
    rows=[[401,219,367],[438,237,382],[477,256,z],[801,256,z],[851,237,384],[893,213,364]]
    sections=[]
    for d,w,h in corner(rows,5):
        ring=[(-w-40,342),(-w-39,h-12),(-w,h),(w,h),(w+39,h-12),(w+40,342)]
        sections.append([(-d,j,k)for j,k in ring])
    lid=loft('roof',sections,['primer']*6,3)
    m=station.die(sheet(lid),'web'if slim else 'primer')
    T=align([0,0,z],[-1,0,0],[0,1,0],[0,0,1])
    contour=poly([(489,-151),(524,-214),(732,-214),(782,-172),(782,172),(732,214),(524,214),(489,151)])
    if slim:
        from forming import quarter,paddle,spun
        # Main plug covers the bus between the two heat packs. Removed
        # vertically by a shop lift. Small side lids allow normal servicing
        # without lifting a four-metre-wide access plug by hand.
        die=station.die
        depth=-6.32
        m-=die(T(prism(contour,depth,2.)),'well')
        curb=inset(contour,1.15)
        gasket=inset(curb,2.11)
        station.land(T(prism(curb-gasket,depth,-.68)),'rail')
        station.land(T(prism(gasket,depth,-5.17)),'well')
        cover=die(T(spun(inset(gasket,.62),-5.17,-.14,1.04)),'jade')
        for side in (-1,1):
            U=lambda geo:T(align([0,0,0],[1,0,0],[0,side,0],[0,0,1])(geo))
            # The return in the side doors takes a gloved hand. Corrosion
            # resistant rolled hinges lie along the datum, below the deck.
            outline=poly([(524,122),(542,105),(690,105),(732,139),
                          (732,174),(720,183),(542,183),(524,169)])
            cover-=die(U(prism(outline,-4.9,3)),'rim')
            lid=die(U(spun(inset(outline,1.29),-4.89,.39,1.12)),'jade')
            for x in (552,685):
                mount=rect(x-13,171.,x+13,181.,1.4)
                lid-=die(U(prism(mount,-3.15,2.)),'well')
                stay=die(U(prism(inset(mount,.82),-3.15,-.34)),'rail')
                axis=align([x,177.8,-.64],[0,1,0],[0,0,1],[1,0,0])
                for a,b in ((-10.2,-5.),(-4.7,4.7),(5.,10.2)):
                    pin=axis(prism(disc(0.,0.,1.36,14),a,b))
                    stay-=die(U(pin),'rim')
                    station.land(U(pin),'rail' if a==-4.7 else 'rim')
                station.land(stay)
            lid=paddle(station,lid,U,592,120,.39,26,14)
            for x,y in ((539,133),(713,143)):
                lid=quarter(station,lid,U,x,y,2.1,.39,flat=True)
            # Two runner beads take the deflection from a maintainer's
            # boot and protect the pockets. Their ends return into the skin.
            bead=poly([(519,65),(526,57),(676,57),(746,110),(746,125),
                       (741,125),(669,73),(526,73)])
            cover+=die(U(spun(bead,-1.86,2.57,3.23)),'jade')
            station.land(lid)
            # Four exposed structural pick-ups with backplates and captive
            # plugs. Tool slots face the outboard end of the lifting truss.
            for x,y in ((542,196),(718,196)):
                foot=rect(x-10,y-7,x+12,y+7,2.8)
                cover-=die(U(prism(foot,-4.5,1.)),'rim')
                pad=die(U(spun(inset(foot,.78),-4.5,-.43,.6)),'rail')
                pad=quarter(station,pad,U,x+1,y,4.3,-.43,tone='bronze',flat=True)
                station.land(pad)
            for x,y in ((507,136),(506,34),(765,134),(765,44)):
                cover=quarter(station,cover,U,x,y,2.26,-.14,tone='web',flat=True)
        station.land(cover)
        station.land(m)
        return station.result()
    notch=rect(729,-62,754,62,7)
    m=panel_cut(m,station,T,contour,('jade' if slim else 'primer','rail'),hinges=[(503,-128),(503,128)],latches=[(766,-153),(766,153)],notch=notch)
    station.land(T(prism(rect(738,-50,745,50,2),-4.5,-1.35)),'deep')
    station.land(m)
    return station.result()
def formed(kind):
    return [*mate(sail(D('Haunch'),kind)),bridge(kind)]
def study():
    key=frames()
    return dict(base=key.values(),hardware=stays(),**{k:[*key.values(),*formed(k)]for k in ('tern','kite')})
if __name__=='__main__':stand(study())
