"""K-01. Dorsal heat rejection and deck access at the real engine bulkheads.
The exchanger occupies the actual open hole; it supersedes the fitted
GALLERY-17. Do not draw both. Coordinates in cm, not authored in camera space.
"""
from forming import *

def at(o,x=(1,0,0),y=(0,1,0),z=(0,0,1)):
    return align(o,x,y,z)

def aftcore():
    d=D('HeatRecovery')
    T=at((-941,0,368.62),(1,0,.081))
    # -1006..-869, 2m wide. Dark airtight bottom under two fin packs.
    border=rect(-72,-109,75,109,6.)
    hole=rect(-61,-97,63,97,3.)
    d.land(T(prism(rect(-66,-101,71,101,2.),-33,-24)),'well')
    jacket=prism(rect(-68,-103,74,103,3)-hole,-27,1.)
    outer=spun(border,-6.,3.8,2.8)-prism(inset(hole,-1.6),-7.,5.)
    rim=d.die(T(jacket+outer),'web')
    lip=prism(inset(hole,-.9)-hole,-2.,3.55)
    d.land(T(lip),'rail')
    # Rear face has two removable draw latches in reach from a workboard.
    for i in (-1,1):
        for x in (-65.9,68.3):
            for y in (9,79):
                rim=quarter(d,rim,T,x,i*y,2.1,3.80,flat=True)
    d.land(rim)
    spine=rect(-62,-4.3,64,4.3,.8)
    d.land(T(spun(spine,-25.,2.,.9)),'rim')
    # Each strip is a folded section with a receding lip. A clear root
    # and the contact at the centre spar are visible at glancing angles.
    for i in (-1,1):
        J=align((0,0,0),(1,0,0),(0,0,1),(0,i,0))
        U=align((0,0,0),(1,0,0),(0,i,0),(0,0,1))
        for x in range(-55,63,6):
            d.land(T(U(prism(rect(x-.5,4,x+.5,97),-24.2,-17.7))),'rim')
        for x in np.linspace(-54,54,9):
            # Same projection for both cartridges. Form the flange before
            # extrusion. Keep the leading edge below the contact hoop.
            vane=poly([(x-6,-11.6),(x-5.16,-11.96),(x+.74,-2.44),
                       (x+5.42,-1.96),(x+5.22,-.55),(x-1.4,-1.18)])
            d.land(T(J(prism(vane,4.18,97.28))),'rail')
            rail=poly([(x-5.34,-11.63),(x-4.1,-12.47),
                       (x+2.78,-2.15),(x+.5,-2.33)])
            d.land(T(J(prism(rail,4.21,97.19))),'rim')
        for y in (28,75):
            # Support structure under the removable vanes. No grille fence.
            d.land(T(U(prism(rect(-62,y-1.35,64,y+1.35),-23,-10.6))),'deep')
    return d.result()

def manifold():
    # Two insulated headers link each half of the exchanger to the engine
    # jacket through a bolted bulkhead coupling. Their bends follow the hull.
    d=D('ThermalSupply')
    shoe=cutcorner(0,122,88,29,5)
    block=spun(shoe,-3.9,11.1,2.2)
    S=at((-941,0,376.08),(1,0,.081),(0,1,-.075))
    d.land(S(prism(inset(shoe,-1.35),-9.3,1.1)),'rim')
    m=d.die(S(block),'primer')
    end=rect(-39.5,188.,42.,219.,5.8)
    d.land(S(prism(inset(end,-.88),-12,1.05)),'deep')
    flange=d.die(S(spun(end,-4,6.4,2)),'web')
    for x in (-32,32):
        for y in (114,130):m=quarter(d,m,S,x,y,1.7,11.1)
        for y in (194.,212.):flange=quarter(d,flange,S,x,y,1.85,6.4)
    d.land(m)
    d.land(flange)
    for x in (-14,14):
        axes=at((x,0,5.6),(1,0,0),(0,0,1),(0,1,0))
        def barrel(r,lo,hi,col,n=28):
            d.land(S(axes(prism(disc(0,0,r,n),lo,hi))),col)
        barrel(4.08,136,187,'rim')
        barrel(4.48,147.,179.,'rail')
        barrel(6.04,132,140,'web',8)
        barrel(5.47,140,146,'bronze')
        barrel(5.72,178.7,183.3,'deep')
        barrel(6.51,183.,192.,'web',8)
        foot=rect(x-9,187.,x+9,211.,2.)
        d.land(S(spun(foot,5.87,13.4,2.2)),'jade')
        d.land(S(prism(disc(x,201,6.,8),13.31,14.35)),'rim')
        d.land(S(prism(disc(x,201,4.6,16),14.35,15.04)),'rail')
    saddle=rect(-28.,158.,28.,164.,1.)
    d.land(S(prism(saddle,-4.1,1.45)),'deep')
    two=prism(saddle,1.45,11.55)
    for x in (-14,14):
        bore=at((x,0,5.6),(1,0,0),(0,0,1),(0,1,0))
        two-=bore(prism(disc(0,0,4.55),156,165))
    d.land(S(two),'web')
    return d.result()

def intake():
    # Two guarded bays. The port one has a live test blade, its 14.5 degree
    # arc and drive stay below the bridges. Preserve the whole 24 cm throat.
    d=D('CoolerComb')
    T=at((-279,216.,344.3),(1,0,-.06298),(0,1,-.178))
    outline=rect(-126,-100,126,100,7.)
    opening=rect(-117,-90.5,117,90.5,3.)
    relief=inset(opening,-2.12)
    flange=spun(outline,-3.55,5.65,4.3)-prism(relief,-12,8)
    # Relief over the inboard spindle: the tip of the vane can rise to
    # -1.88 in this plane, before the frame itself is lifted off.
    tangent=prism(rect(-135,-9.,135,22.5),-9.,-.46)
    m=d.die(T(flange-tangent),'web')
    d.land(T(prism(relief-opening,-3.55,4.4)-tangent),'rail')
    d.land(T(prism(opening-inset(opening,1.),-3.5,2.9)-tangent),'rim')
    # Pin ends retained at narrow side rails. Guard profiles rolled over
    # to take a boot, below the crown of the vent.
    for x in (-108.,-42.,42.,108.):
        foot=rect(x-1.74,-92,x+1.74,92,.55)
        d.land(T(spun(foot,1.05,4.75,.72)),'rim')
        for hand in (-1,1):
            y=hand*95.2
            fast=cutcorner(x,y,10.,7.4,1.4)
            m-=d.die(T(prism(fast,2,7)),'deep')
            cap=d.die(T(spun(inset(fast,.4),2.0,5.23,.46)),'rail')
            cap=quarter(d,cap,T,x,y,1.54,5.23,tone='rim')
            d.land(cap)
    for s in (-1,1):
        for y in (-71.,0.,71.):
            m=quarter(d,m,T,s*121.73,y,1.59,5.65)
    d.land(m)
    return d.result()

def heatbanks():
    return [aftcore(),*mate(manifold()),*mate(intake())]

# The four old bars and their squared end blocks are disconnected shells
# inside real sheared recesses. Refuse to cut any part of the parent lid.
def handle_faces(g):
    reject=np.zeros(len(g.idx),bool)
    if g.name!='part_02484':return reject
    p=g.xyz
    for x,y,z,dx,dy in lockplanes:
        for s in (-1,1):
            X=p[:,:,0]-x;Y=p[:,:,1]*s-y
            h=p[:,:,2]-z-dx*X-dy*Y
            inside=(abs(X)<16.8)&(abs(Y)<6.23)&(h>-9.)&(h<.8)
            take=inside.all(1)
            if take.sum()!=70 or np.intersect1d(g.idx[take],g.idx[~take]).size:
                raise ValueError((g.name,x,s,take.sum(),np.unique(g.mat[take])))
            reject|=take
    return reject
lockplanes=[(200,232,317.47,-.01455,-.0576),(518,216,300.26,-.158,-.043)]

def flush_locks():
    # The long release cam sits aft of the folded handle. The short stroke
    # of the latch is protected from a shoe by the raised ends of the casting.
    d=D('ShoulderPulls')
    for x,y,z,a,b in lockplanes:
        T=at((x,y,z),(1,0,a),(0,1,b))
        shoe=cutcorner(0,0,42.7,37.5,3.05)
        bowl=cutcorner(0,-.34,35.,31.2,2.5)
        plate=d.die(T(spun(shoe,-2.85,1.28,1.21)-prism(bowl,-5,4)),'web')
        d.land(T(prism(bowl,-6.12,-5.)),'well')
        d.land(T(prism(bowl-inset(bowl,1.),-5.17,.94)),'rim')
        for side in (-1,1):
            u=side*19.16
            for v in (-12.,12.):plate=quarter(d,plate,T,u,v,1.15,1.28,tone='rail')
        d.land(plate)
        axle=at((0,10.6,-2.44),(0,1,0),(0,0,1),(1,0,0))
        d.land(T(axle(prism(disc(0,0,1.47,18),-16.64,16.64))),'bronze')
        for s in (-1,1):
            j=15.35*s
            foot=rect(j-1.33,5.68,j+1.33,14.36,.97)
            d.land(T(spun(foot,-5.36,.23,.49)),'rim')
        loop=poly([(-13.7,12.7),(-13.7,-3.75),(-10.9,-6.79),
                   (10.9,-6.79),(13.7,-3.75),(13.7,12.7),(10.,12.7),
                   (10.,-.8),(8.,-2.3),(-8.,-2.3),(-10.,-.8),(-10.,12.7)])
        grab=spun(loop,-3.95,-.26,.67)-axle(prism(disc(0,0,1.51,18),-15,15))
        d.land(T(grab),'rail')
        key=d.die(T(spun(cutcorner(0,-11,13.3,6.4,1.6),-5.2,-.19,.78)),'rim')
        d.land(quarter(d,key,T,0,-11,2.43,-.19,tone='bronze',flat=True))
    return d.result()

# Each section of the shallow spine can be removed between existing bulkheads.
# A common seal with stepped side folds sheds debris into open side drains.
def spine():
    d=D('DistributionCovers')
    U=at((0,0,327.24),(1,0,-.0178))
    root=poly([(-103,-39),(-95,-48),(368,-48),(405,-27),(405,27),(368,48),(-95,48),(-103,39)])
    d.land(U(spun(root,-3.1,1.57,1.11)),'deep')
    for i,(a,b) in enumerate([(-101,65.8),(67.,230.),(231.2,403.)]):
        boundary=rect(a,-45.,b,45.,5.)^inset(root,1.65)
        spring=spun(boundary,1.57,6.64,2.75)
        # Keep the original forward taper rather than cutting a full-width
        # cover that crosses onto the windscreen sill.
        m=d.die(U(spring),'web' if i==1 else 'primer')
        for s in (-1,1):
            line=at((0,0,0),(1,0,0),(0,s,0))
            flute=poly([(a+23.,28.),(b-36.,28.),(b-30.,32.),
                        (b-32.,34.7),(a+18.,34.7),(a+17.,32.5)])
            m-=d.die(U(line(prism(flute,4.82,7.7))),'rim')
            d.land(U(line(prism(inset(flute,.78),4.81,5.34))),'web' if i!=1 else 'jade')
            for x in (a+9.,b-(24 if i==2 else 9)):
                m=quarter(d,m,U,x,s*31.,2.43,6.64,flat=True)
        # Real rebate for a double-lever release; no nominal handle on
        # the top face. The crew member kneels on the adjacent tread.
        m=paddle(d,m,U,a+27,0,6.64,12.,24.)
        d.land(m)
    # A continuous tread next to the ladder route. Blunt rolled ends,
    # interrupted at the two expansion joints. Mounts have a central load web.
    for sign in (-1.,):
        T=at((0,sign*84.,327.28),(1,0,-.0161),(0,sign,0))
        for a,b in [(-96.,-4.),(.5,103.)]:
            outline=rect(a,-27.,b,27.,5.)
            sole=rect(a+4,-21.5,b-4,21.5,3.)
            base=d.die(T(spun(outline,-2.25,2.85,1.48)-prism(sole,1.1,4.)),'web')
            d.land(T(prism(inset(sole,.56),1.1,1.75)),'rim')
            for x in np.arange(a+10,b-6,8.15):
                tread=poly([(x-3.,-18.8),(x+.8,-18.8),(x+3.,18.8),(x-.8,18.8)])
                d.land(T(spun(tread,1.75,2.99,.45)),'rail')
            for s in (-1.,1.):
                for x in [a+8.,b-8.]:
                    base=quarter(d,base,T,x,24.19*s,1.34,2.85,tone='web')
            d.land(base)
    return d.result()

def roof():
    return [*heatbanks(),*mate(flush_locks()),spine()]
