"""K01 forward service shoulders and forepeak.

The deck datum and glazings are real. The knees either side of the pressure
shell are deliberately different. The roof access cassette must slide on port.
"""
from crowns import *
from haunch44 import sail
def blank(d,tag,sections,radii,colour):
    return d.die(sheet(loft(tag,sections,[colour]*len(radii),rad=radii)),colour)

def flat(tag,o,x,y,z,a,lo,hi):
    tag.land(align(o,x,y,z)(prism(a,lo,hi)),'rail')

def hatch(d,m,T,loop,edges,lugs,*,colour='primer',handle=None):
    # Inner draw lip, a gasket in the routed seat, then a folded cap.
    area=poly(loop)
    m=m-d.die(T(prism(area,-9,3)),'deep')
    lip=inset(area,1.2)
    inner=inset(lip,1.45)
    d.land(T(prism(lip-inner,-9,-1.66)),'rail')
    gasket=inset(inner,.37)
    d.land(T(prism(inner,-9,-6.5)),'well')
    cap=d.die(T(prism(gasket,-6.5,-.49)),colour)
    for x,y in edges:
        # Inset leaf with a roll pin along the edge
        cap=cap-d.die(T(prism(rect(x-2.8,y-6.7,x+2.8,y+6.7,1),-4.6,1)),'rim')
        d.land(T(prism(rect(x-2.4,y-6.35,x+2.4,y+6.35,.8),-4.6,-1.15)),'rail')
        pin=align([x,y,-1.21],[1,0,0],[0,0,1],[0,1,0])
        d.land(T(pin(prism(disc(0,0,1.02,14),-5.2,5.2))),'rim')
    for x,y in lugs:
        cap=cap-d.die(T(prism(disc(x,y,1.88,20),-3.6,2)),'well')
        collar=disc(x,y,1.47,20)
        d.land(T(prism(collar-disc(x,y,1.09),-3.6,-.86)),'rail')
        plate=prism(disc(x,y,1),-3.6,-.92)-prism(rect(x-.21,y-.79,x+.21,y+.79),-1.7,0)
        d.land(T(plate),'web')
    if handle:
        x,y=handle
        cap=cap-d.die(T(prism(rect(x-14.5,y-6.7,x+14.5,y+5.3,3.2),-5.45,1.2)),'well')
        # A recessed sprung paddle opens the service lid from below.
        metal=prism(rect(x-13.1,y-.8,x+13.1,y+4.5,1),-5.45,-.91)
        d.land(T(metal),'rail')
        d.land(T(prism(rect(x-11.7,y-2.5,x+11.7,y-.8,.85),-2.3,-.94)),'web')
    d.land(cap)
    return m

# The upper lip recedes from the attitude thruster and then descends
# to the chine ahead of the pilot. The outer face is one analytic plane.
TRACK=[
# x; y; underside, upper knuckle, inboard top, inboard edge, foot in hull
[154,369,103,233,259,348,343],
[167,387,92,264,284,340,341],
[193,398-.071*193,76,272,305,314,340],
[384,398-.071*384,78,272,307,306,322],
[445,398-.071*445,78,272,302,292,305],
[492,398-.071*492,78,254,292,284,298],
[544,398-.071*544,77,209,256,299,295],
[579,398-.071*579,65,174,194,312,294],
[644,398-.071*644,58,168,184,310,294],
[685,349,48,153,174,301,290],
[748,338,34,128,157,285,281],
[826,318,22,91,115,269,257],
[878,299,16,70,89,262,254],
[899,287,15,53,65,264,257]]
def cheek(hand,kind):
    slim=kind=='tern'
    d=D('StarboardCheek' if hand>0 else 'PortCheek')
    rows=TRACK if hand>0 else [[414,345,113,235,264,319,314],[431,398-.071*431,90,257,280,312,311]]+TRACK[4:]
    sections=[]
    for x,o,b,h,c,i,j in corner(rows,10):
        mid=min(max((o+i)/2+5,i+3),o-6)
        gap=min(15,(h-b)*.25)
        Y=[(j,b+3),(j+1,b+19),(i,c-16),(i+1,c-6),(mid,h+7),(o,h),
           (o,b+gap),(o-6,b+3),(o-13,b-2)]
        sections.append([(x,y,z)for y,z in Y])
    T=align([0,398,0],[1,-.071,0],[0,0,1],[0,1,0])
    m=blank(d,'Sill',sections,[1,1,1,2.8,3,2.4,1.6,1,1],'primer')
    if hand>0:
        # Inside of the cheek is the OUTER wall of the pocket. A straight
        # return carries the sliding door behind the change of section.
        m-=d.die(prism(rect(130,322.7,187.5,348.4),-3.,276.),'rim')
        # This is the flat registration panel; the serial is applied
        # at the true K01 paint datum. The inspection lid opens separately.
        reg=poly([(190,146),(216,128),(401,128),(426,153),(426,255),
                  (410,263),(199,263),(190,254)])
        m=panel_cut(m,d,T,reg,('primer','web'),depth=6,edge=.91,lip=.7,
             latches=[(x,y)for x in (202,414)for y in (156,246)])
        opening=[(436,168),(466,142),(522,142),(532,151),(532,208),(478,253),(449,253),(436,238)]
        m=hatch(d,m,T,opening,[(443,185),(443,223)],[(501,153),(519,195)],
            colour='jade' if slim else 'web',handle=(486,188))
    else:
        m=hatch(d,m,T,[(442,162),(467,142),(524,142),(532,152),(532,208),
                       (478,253),(450,253),(442,245)],[(451,180),(451,225)],
                       [(515,158),(519,198)],colour='jade',handle=(486,187))
    # Keep the frame edge unbroken from the jamb to the serial.
    # The cooling cassette ends below the side thruster; each vane reaches
    # the two inturned lips. There is no blind trench under the registration.
    cut=poly([(505,111),(536,87),(639,87),(656,101),
              (656,132),(639,149),(571,149),(517,129)])
    m=m-d.die(T(prism(cut,-14,5)),'deep')
    wall=inset(cut,1.41); seal=inset(cut,3.74)
    d.land(T(prism(wall-seal,-14,-2.36)),'rail')
    d.land(T(prism(seal,-14,-12.9)),'well')
    for j in range(9):
        x=506+15*j
        w=seal^poly([(x,86),(x+3.7,86),(x+28.9,152),(x+25.2,152)])
        if not w.is_empty():
            g=prism(w,-12.9,-4.0)
            d.land(T(g),'rim')
    # Punched stone guard attaching to the outer rail
    for u,v in [(523,114),(645,109),(642,132)]:
        d.land(T(prism(disc(u,v,1.27,16),-12.9,-4.32)),'rail')
    d.land(m)
    skin=d.result()
    return skin if hand>0 else mirror(skin,'')
# One continuous rolled gunwale. Lines are measured once on the near side.
# First column is length along the chine. The last section is the nose CL.
# Cast end shoes and folded replaceable wear sections.
from chine45 import rails

def shore_power():
    from forming import spun,quarter
    # Same area as the old ground service graphic. Its hooks clip onto the
    # actual vertical frames of the vestibule, not the folding stair or lift.
    # The access gangway is station-side. This is an unpowered, capped bay.
    d=D('ShoreSupply')
    U=align([0,-362.03,0],[1,0,0],[0,.00729,1],[0,-1.,0])
    # Inner pan behind the walking plate; its crown is below the window sills.
    outline=poly([(-151,91),(-151,254),(-126,279),(295,279),
         (317,257),(317,90),(175,90),(149,77),(-112,77)])
    # At the front there is only 3 cm between the plate and the pocket.
    # The door slides INBOARD. This shallow edge retains the outer seal.
    liner=spun(outline,-1.09,3.85,2.94)
    liner-=prism(rect(237,86,331,286),-3.,.14)
    m=d.die(U(liner),'primer')
    # Registration sheet spans the closed pocket. Fasten it from outside,
    # never pass a stud through moving sheet metal.
    reg=poly([(157,119),(285,119),(303,137),(303,245),(287,261),(171,261),(157,247)])
    m=panel_cut(m,d,lambda obj:U(obj.translate([0.,0.,3.85])),reg,('primer','web'),depth=2.87,edge=.96,lip=.53,
          latches=[(x,y)for x in (172,288) for y in (137,243)])
    pocket=poly([(-140,123),(-140,237),(-116,263),(110,263),(144,229),(144,123),
                 (124,103),(-111,103)])
    m-=d.die(U(prism(pocket,2.1,6)),'well')
    pan=spun(inset(pocket,1.64),2.1,12.4,7.54)
    n=d.die(U(pan),'web')
    # Recessed sockets are accessible individually with the power bar
    # in place. The centre houses a protected diagnostic connector.
    for sign in (-1.,1.):
        V=lambda obj:U(align([0,0,0],[sign,0,0],[0,1,0],[0,0,1])(obj))
        aperture=poly([(48,146),(94,146),(118,168),(118,216),
                       (105,226),(52,226),(42,216),(42,155)])
        n-=d.die(V(prism(aperture,3.6,14)),'rim')
        seat=d.die(V(prism(inset(aperture,1.2),3.6,5.84)),'web')
        for x,y in ((52,157),(102,167),(52,215),(102,215)):
            seat=quarter(d,seat,V,x,y,1.67,5.84,flat=True)
        d.land(seat)
        cx=79.;cy=188.
        r=25. if sign<0 else 19.
        flange=disc(cx,cy,r+3.4,12)
        collar=disc(cx,cy,r,44)
        d.land(V(spun(flange,5.84,7.42,.63)),'rail')
        d.land(V(prism(collar-inset(collar,2.1),7.42,10.54)),'bronze')
        d.land(V(prism(inset(collar,2.26),7.42,11.67)),'rim')
        cap=spun(inset(collar,4.21),11.67,13.85,.96)
        d.land(V(cap),'jade')
        wing=rect(cx-r*.43,cy-2.22,cx+r*.43,cy+2.22,1.3)
        d.land(V(spun(wing,13.85,16.03,.77)),'rail')
        for x,y in [(24.,129.),(107.,129.),(30.,246.),(97.,246.)]:
            n=quarter(d,n,V,x,y,1.78,12.4,tone='rim',flat=True)
        # Drain below the retention housing, down the sloping flange.
        out=rect(63,126.5,95,131,1.35)
        n-=d.die(V(prism(out,8,14)),'rim')
    service=rect(-34.,151.,34.,206.,6.)
    n=panel_cut(n,d,lambda obj:U(obj.translate([0.,0.,12.4])),service,('jade','rail'),depth=6.2,
        edge=1.,lip=.7,hinges=[(-26,166),(-26,191)],latches=[(26,178)],notch=rect(-14,168,13,177,1.6))
    d.land(n)
    d.land(m)
    return d.result()

def tail(kind):return [*mate(sail(D('Haunch'),kind)),bridge(kind)]
def forward(kind,form=None):
    return [cheek(1,kind),cheek(-1,kind),rails(kind,form)]+([shore_power()] if kind=='tern' else [])
def package2(kind,form=None):
    return [*tail(kind),*forward(kind,form)]
def draw(builder=package2):
    key=frames()
    stand(dict(base=key.values(),hardware=stays(),**{k:[*key.values(),*builder(k)]for k in ('tern','kite')}))
if __name__=='__main__':draw()
