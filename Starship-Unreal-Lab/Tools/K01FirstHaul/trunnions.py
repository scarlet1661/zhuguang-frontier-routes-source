"""Replaceable packers and jacking surfaces below the original pressure vessel.
All dimensions in vessel cm. Clear openings derived from the actual door hinge
and the aft travel limit, not a shrink of the forward undercarriage.
"""
from forming import *
from crowns import panel_cut

def recess(d,pad,T,x,y,w,J=0.):
    # The centre bore receives a workshop trestle pin. An annular wear
    # plate transmits the force into the longeron. There is no loose cap.
    r=w*.5
    a=disc(x,y,r,32)
    pad-=d.die(T(prism(a,J-6,J+1)),'well')
    land=inset(a,.098*r)
    boss=disc(x,y,.48*r,28)
    d.land(T(prism(land-boss,J-6,J-.78)),'rail')
    d.land(T(prism(disc(x,y,.44*r,28)-disc(x,y,.26*r,24),J-6,J-1.45)),'bronze')
    d.land(T(prism(disc(x,y,.255*r,24),J-6,J-4.14)),'deep')
    return pad

def jamb(d,m,T):
    # Clearance at roll 92° is wider than at closed. The inside wear strip
    # starts outside this limit and returns under the unchanged hinge bed.
    # The front and aft bays accept the identical clamshells and shoe.
    core=rect(-51.4,-44.8,51.4,44.8,.76)
    cavity=rect(-53.58,-46.82,53.58,46.82,1.56)
    plate=rect(-65.5,-52.,65.5,52.,4.2)
    m-=d.die(T(prism(cavity,-120,17)),'deep')
    m-=d.die(T(prism(plate,-4,4)),'deep')
    d.land(T(prism(inset(plate,.74)-cavity,-4.,-.4)),'web')
    d.land(T(prism(cavity-core,-3.,-.72)),'rim')
    for x in (-59.,59.):
        for y in (-41.,-29.,29.,41.):
            d.land(T(spun(disc(x,y,1.46,18),-.44,.08,.23)),'rail')
    return m

def rear():
    d=D('AftTrunnionBed')
    # Trapezoidal skirt under the rear cross-frame. The old moulding
    # tapered for 4.7 m before the well; the real support spar ends at -640.
    # The servicing plane stays 2.5 cm below the aft gear cassette.
    banks=[
        [641,344,52,57,22,8],[676,342,69,78,19,9],
        [714,340,78,88,18,10],[742,340,79,90,18,10],
        [873,340,79,90,18,10],[910,342,75,86,21,10],
        [943,346,60,61,24,7]]
    frames=[]
    for X,y,w,h,inside,fall in corner(banks,3.4,3):
        e=y-w;u=y+w
        row=[(e+6,inside-10),(e,inside-3),(e,h-fall),(e+14,h),
             (u-14,h),(u,h-fall),(u,inside-3),(u-6,inside-10)]
        frames.append([(-X,a,-b)for a,b in row])
    m=d.stamp(loft('HeelSpar',frames,
              ['deep','rim','rail','rim','rail','rim','deep','deep'],.92))
    T=align([-802.,340.,-119.54],[1,0,0],[0,1,0],[0,0,-1])
    # Bolt a separately replaceable octagonal cassette surround to the spar.
    # Form a 3-sided draw back to the cassette lip. The face for the
    # captive bolts stays level; the return tapers within the carriage.
    row=lambda p,z:[[x,y,z] for x,y in p]
    outer=[(-91,-48),(-75,-76),(72,-76),(85,-48),(85,48),(72,76),(-75,76),(-91,48)]
    edge=[(-76,-43),(-66,-54),(64,-54),(75,-43),(75,43),(64,54),(-66,54),(-76,43)]
    skirt=[row(outer,-46.),row(outer,-32.),row(edge,-3.),row(edge,0.)]
    plate=d.die(T(sheet(loft('CaseTurn',skirt,['rim']*8,.85))),'rim')
    m+=plate
    m=jamb(d,m,T)
    # Narrow horizontal split ahead of each bearing. Real access to the
    # removable pin, always on a planar side of the skirt.
    for flag in (-1,1):
        S=align([-802,340+flag*79,-44],[1,0,0],[0,0,-1],[0,flag,0])
        land=rect(-54,-8,52,25,3)
        m=panel_cut(m,d,S,land,('rail','rim'),edge=.86,lip=.55,depth=4.8,
            latches=[(x,9)for x in (-46,44)],notch=rect(-19,5,17,14,1.6))
    # Cast shoulders provide four hard stops for a shop stand.
    for x in [-55,52]:
        for side in [-56,56]:
            m=quarter(d,m,T,x,side,1.87,0.,tone='rail')
    d.land(m)
    return d.result()

def front():
    d=D('FrontTrunnionBed')
    # From the column inboard of the side thruster to the existing keel.
    T=align([561.,180.,-70.7],[1,0,0],[0,1,0],[0,0,-1])
    outline=poly([(-173,-46),(-156,-86),(36,-86),(94,-73),(104,-54),(104,25),
                  (78,56),(56,66),(-119,66),(-167,36),(-173,18)])
    m=d.die(T(spun(outline,-13.2,.0,4.8)),'rim')
    m=jamb(d,m,T)
    m=panel_cut(m,d,T,poly([(-148,-42),(-136,-57),(-89,-57),(-78,-49),
            (-78,29),(-89,44),(-127,44),(-148,28)]),
            ('jade','rim'),edge=1.35,lip=.71,
            latches=[(-134,-40),(-91,-40),(-93,26),(-127,26)])
    R=align([449.,172.,-70.46],[1,0,0],[0,1,0],[0,0,-1])
    # A jack fitting goes through the panel. The external removable collar
    # has a keyway; a mechanic can block the nose before lowering a leg.
    d.s[-1]-=d.die(R(prism(disc(0,0,13.4,32),-6.,2.)),'well')
    pin=d.die(R(spun(disc(0,0,14,32),-4.96,2.3,.97)),'deep')
    pin=recess(d,pin,R,0,0,22.,2.3)
    d.land(pin)
    for x in [-33.,45.]:
        m=quarter(d,m,T,x,-71,1.9,0.)
    d.land(m)
    return d.result()
def front_keel():
    d=D('ForeKeel')
    # The tunnel cover carries the nose cross-member. Both tips turn
    # INTO the existing keel just forward of the transverse cargo opening.
    track=[[235,68,69],[268,83,78],[320,91,80],[632,91,80],
           [701,92,79],[818,87,78],[880,79,77],[969,58,65],
           [1019,52,54],[1053,49,43]]
    sec=[]
    for X,w,h in corner(track,7):
        r=[(-w,min(42,h-19)),(-w,h-11),(-w+6,h-6),(-w+19,h),(w-19,h),(w-6,h-6),(w,h-11),(w,min(42,h-19))]
        sec.append([(X,y,-z)for y,z in r])
    m=d.stamp(loft('Tunnel',sec,['deep','deep','rim','rim','rim','deep','deep','deep'],1.6))
    T=align([0,0,-80],[1,0,0],[0,1,0],[0,0,-1])
    for a,b in [(339,450),(457,610)]:
        area=rect(a,-61,b,61,11.6)
        m=panel_cut(m,d,T,area,('deep','rail'),edge=1.31,lip=.75,depth=7.5,
             hinges=[(a+6,j)for j in (-36,36)],latches=[(b-9,j)for j in (-38,38)],
             notch=rect(b-19,-15,b-8,15,2.2))
    d.land(m)
    return d.result()

def aft_keel():
    # Original 928 sole envelope. Fold up into the old seal returns across
    # the stowed cargo drawer. The aft flange runs onto the transom frame.
    d=D('KeelBeam')
    track=[[-1134,81,9,5],[-1103,104,23,14],[-1051,128,52.5,32],
           [-984,141,79,54],[-901,149,80,55],[-730,159,80,55],
           [-363,159,80,55],[-267,157,80,60],[-214,155,80,68],
           [98,145,80,68],[190,135,80,68],[226,119,80,68],[261,98,78,67],[314,72,71,60]]
    sections=[]
    for x,w,h,join in corner(track,10,3):
        # x -365...+133: no skirt down inside the folded freight lift.
        chine=min(74,w*.68)
        knee=.54*w+.46*chine
        floor=join+(h-join)*.32
        wall=[(w-3,max(0,join-11)),(w,join),(knee,floor),
              (chine+6,h-2),(chine,h)]
        r=[(-u,-z) for u,z in wall]+[(u,-z) for u,z in wall[::-1]]
        sections.append([(x,y,z) for y,z in r])
    m=d.stamp(loft('Centre',sections,['deep','rim','rim','rail','rim','rail','rim','rim','deep','deep'],.88))
    T=align([0.,0.,-80.],[1,0,0],[0,1,0],[0,0,-1])
    # Each drop-out length fits BETWEEN bulkheads. Coupled aft services
    # can be disconnected without lowering the entire belly of the ship.
    for a,b in [(-858,-656),(-646,-421),(-157,68),(77,206)]:
        plate=rect(a,-62,b,62,15.4)
        m=panel_cut(m,d,T,plate,('deep','rail'),edge=1.32,lip=.74,depth=5.,
            hinges=[(a+8,j)for j in (-34,34)],latches=[(b-10,j)for j in (-32,32)],
            notch=rect(b-19,-15,b-8,15,2.2))
        inside=d.s.pop()
        for side in (-1,1):
            rib=rect(a+21,side*32-4.,b-36,side*32+4.,3.3)
            inside+=d.die(T(spun(rib,-3.,.95,1.63)),'rim')
        d.land(inside)
    # Twin lift hardpoints on the heavy crossmembers. Same collar as the
    # nose gear attachment, but recessed within the bottom rub line.
    for x in (-926.,-311.):
        for y in (-47.,47.):
            m=recess(d,m,T,x,y,23.,0.)
    d.land(m)
    return d.result()

def keel():
    return [*mate(rear()),*mate(front()),front_keel(),aft_keel()]
