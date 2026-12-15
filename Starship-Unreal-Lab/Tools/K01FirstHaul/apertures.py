"""Mobile surface assemblies. Ship cm at the CLOSED pose. These have no
independent animation. Each one is a child of an existing real mechanism.
"""
from forming import *
from functools import lru_cache

def vestibule(s):
    # Outer leaf, 95 cm horizontal stroke. Keep the original pressure door,
    # glazing, port and edge seals. Everything goes into the same pocket.
    d=D('VestibuleFwd' if s>0 else 'VestibuleAft')
    T=align((0,340.56,0),(s,0,0),(0,0,1),(0,1,0))
    # The whole outer sheet shares the return of the pressure leaf. The
    # last 17 cm along the back edge runs behind the narrow shoulder throat.
    iris=disc(45,160,14.9,112)
    outline=poly([(3.45,5.5),(84.93,5.5),(84.93,232.),(65.,232.),
                  (43.,222.),(3.45,222.)])
    skirt=prism(outline,-.42,.56)
    dies=poly([(3.45,5.5),(50.,5.5),(67.2,22.7),(67.2,204.),(48.,214.),
               (3.45,214.)])
    ring=disc(45.,160.,19.55,112)
    whole=skirt+spun(dies,-.34,2.78,2.04)
    box=d.die(T(whole-prism(iris,-2,7)),'web')
    # Metal bite plate, low around the sill, carries impacts from boots.
    sill=poly([(3.45,5.5),(50.,5.5),(67.2,22.7),(67.2,29.6),
               (19.5,29.6),(14.,35.1),(3.45,35.1)])
    box-=d.die(T(prism(sill,.11,6)),'rim')
    kick=d.die(T(spun(inset(sill,.65),.11,2.42,.48)),'rail')
    for x in (8.,46.):
        kick=quarter(d,kick,T,x,16.,1.1,2.42,tone='rim')
    d.land(kick)
    # Rolled glazing stop. Drain at six o'clock, pulled up from seven
    # points around the original pane. Light comes through the original hole.
    box-=d.die(T(prism(ring,.38,5.)),'well')
    # A compressed weather cord, flush with the stop perimeter, closes the
    # former 4.8 mm empty channel. The 6 o'clock weep slot remains clear.
    lip=prism(ring-inset(ring,.211),.38,2.731)
    lip-=prism(rect(44.,139.,46.,146.),2.34,4.)
    d.land(T(lip),'toolBand')
    rim=spun(inset(ring,.211),.38,3.49,.91)-prism(iris,-1,5)
    rim-=prism(rect(44.,139.,46.,146.),2.39,5.)
    bearing=d.die(T(rim),'rail')
    for degrees in [32,90,148,213,258,282,327]:
        a=math.radians(degrees)
        bearing=quarter(d,bearing,T,45+17.37*math.cos(a),160+17.37*math.sin(a),.974,3.49)
    d.land(bearing)
    d.land(T(prism(iris-disc(45.,160.,13.96,112),.29,2.16)),'bronze')
    # Both leaves take one fold above the kick. The line carries through
    # the meeting joint. No upright rectangular cover over the old door.
    fold=poly([(50.,44.),(57.,43.),(60.,48.),(60.,108.),(40.,128.),(29.,128.),(50.,105.)])
    box+=d.die(T(spun(fold,2.39,3.69,1.08)),'web')
    # A narrow recessed rail stiffens the advancing edge; it terminates at
    # the strike rather than crossing through the release handle.
    for y,z in [(38,108)]:
        slot=rect(5.8,y,9.8,z,1.4)
        box-=d.die(T(prism(slot,1.82,4.)),'rail')
        d.land(T(spun(inset(slot,.35),1.82,2.72,.24)),'rail')
    for u,v in ((15.,189.),(57.,193.)):
        box=quarter(d,box,T,u,v,1.2,2.78,tone='rim',flat=True)
    release=rect(6.4,117.,18.5,141.,2.0)
    box-=d.die(T(prism(release,.41,6)),'well')
    latch=d.die(T(spun(inset(release,.62),.41,3.6,.71)),'rim' if s<0 else 'rail')
    if s<0:
        latch=quarter(d,latch,T,12.45,134.,2.4,3.6,tone='bronze',flat=True)
        latch-=d.die(T(prism(rect(9.4,119,15.5,129.6,.96),.89,4.)),'deep')
        d.land(T(spun(rect(9.9,124.8,15.,128.8,1.05),.89,3.93,.62)),'ochre')
    else:
        # Strike and flush inspection face; no second release.
        for h in [122.,135.5]:
            latch=quarter(d,latch,T,12.45,h,1.5,3.6,flat=True)
    d.land(latch)
    d.land(box)
    return d.result()

def door_leaf(inward):
    # Factory local coordinates at the existing knuckle. Offset from the
    # inside ribs, never widen the paired doors or change their trajectories.
    d=D('InboardLeaf' if inward else 'OutboardLeaf')
    T=align((0,0,-.775),(1,0,0),(0,1 if inward else -1,0),(0,0,-1))
    edge=rect(-47.46,2.62,47.46,38.92,2.33)
    blank=spun(edge,-.13,1.07,.7)
    m=d.die(T(blank),'jade')
    # Shallow structural swages from the two hinge positions to the latch seam.
    # Undercut returns. Wear strips on the edges, clear of the leading joint.
    for s in (-1,1):
        span=align((0,0,0),(s,0,0),(0,1,0),(0,0,1))
        rib=poly([(6.4,33.3),(8,31.4),(22.6,10.6),(27.9,10.6),
                  (25.7,14.1),(11.,33.3)])
        m-=d.die(T(span(prism(rib,.22,1.6))),'rim')
        d.land(T(span(prism(inset(rib,.52),.22,.61))),'web')
        lug=rect(27.,5.3,43.95,14.52,1.25)
        m-=d.die(T(span(prism(lug,.13,1.6))),'deep')
        shoe=d.die(T(span(spun(inset(lug,.37),.13,1.38,.34))),'rim')
        for x in [30.6,40.45]:
            shoe=quarter(d,shoe,lambda obj:T(span(obj)),x,9.91,1.24,1.38,tone='rail')
        d.land(shoe)
    strike=rect(-5.8,23.41,5.8,37.48,1.25)
    m-=d.die(T(prism(strike,.13,1.4)),'well')
    q=d.die(T(spun(inset(strike,.5),.13,1.61,.44)),'web')
    q=quarter(d,q,T,0,29.,1.66,1.61,tone='bronze')
    d.land(q)
    d.land(m)
    return d.result()

def top_step():
    # Mount in the existing U-shaped folding frame. A flight boot can now
    # rest on a full grating at the change of pitch, not only the front bar.
    d=D('TreadSieve')
    T=align([0.,0.,0.],[1,0,0],[0,0,-1],[0,-1,0])
    edge=rect(-25.33,3.5,25.33,18.35,1.)
    web=spun(edge,-.88,.65,.38)
    m=d.die(T(web),'rail')
    for z in (7.1,13.1):
        for x in (-16,-8,0,8,16):
            slot=rect(x-2.92,z-1.32,x+2.92,z+1.32,.94)
            m-=d.die(T(prism(slot,-2.,2.)),'rim')
    for z in (4.13,9.83,16.25):
        for x in (-16.,0.,16.):
            land=rect(x-7.4,z-.39,x+7.4,z+.39,.32)
            m+=d.die(T(spun(land,.27,1.02,.16)),'rail')
    for x in (-22.5,22.5):
        for z in (6.,15.):
            m=quarter(d,m,T,x,z,.94,.65)
    d.land(m)
    return d.result()

def climbing_section(index):
    # Factory swaged foot flats on the existing 35 mm round rungs. Remain
    # within the thickness of the side boxes while the sections telescope.
    d=D('StairGrip'+str(index))
    T=align([0.,0.,0.],[1,0,0],[0,0,-1],[0,-1,0])
    radius=26.3-index*2.5
    for z in (12.,40.,68.):
        profile=rect(-radius,z-2.1,radius,z+1.72,.47)
        m=d.die(T(spun(profile,-1.25,1.38,.31)),'web')
        # Two feet can be planted either side. Break the grippy face in
        # the centre so mud can fall out; the old tube stays the backbone.
        for x in (-radius*.45,radius*.45):
            w=radius*.38
            top=align([x,0,-z+1.94],[1,0,0],[0,1,0],[0,0,1])
            face=rect(-w,-1.08,w,1.08,.34)
            pad=spun(face,-1,.38,.19)
            for j in np.arange(-w+1,w,.96):
                pad-=prism(rect(j-.12,-1.27,j+.12,1.27),.17,.72)
            m+=d.die(top(pad),'rim')
        d.land(m)
    return d.result()

def low_cover():
    # A pair of line-release pawls align with the upper corners of the
    # lower controller bay. Measure normal to the existing 30 degree lid.
    d=D('ControllerPan')
    T=align([0,-.39,0],[1,.020,0],[0,-.5768,1],[0,-.866,-.5])
    cut=poly([(-52.4,7),(-48,4.8),(46,4.8),(51.2,7),(51.2,29),(45,33.4),(-45,33.4),(-52.4,29)])
    m=d.die(T(spun(cut,-.91,1.37,.63)),'web')
    pan=poly([(-38,8.8),(38,8.8),(44,13),(44,21),(38,28),(-38,28),(-44,21),(-44,13)])
    m-=d.die(T(prism(pan,.14,4)),'rim')
    m+=d.die(T(spun(inset(pan,1.02),-.2,.81,.34)),'web')
    for x in (-47.,47.):
        m=quarter(d,m,T,x,24.,2.1,1.37,tone='rail',flat=True)
        m=quarter(d,m,T,x,10.1,.98,1.37,tone='rim')
    d.land(m)
    return d.result()

@lru_cache(maxsize=1)
def upgrades():
    return {'PortSkinFwd84':vestibule(1),'PortSkinAft84':vestibule(-1),
            'RoofStep':top_step(),'RoofLid':low_cover(),
            **{'RoofFlight'+str(i):climbing_section(i) for i in range(4)},
            'Box_DoorIn':door_leaf(True),'Box_DoorOut':door_leaf(False)}
