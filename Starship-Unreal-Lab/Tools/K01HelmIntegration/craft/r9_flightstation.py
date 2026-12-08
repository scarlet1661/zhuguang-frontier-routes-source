"""Forward cabin fit-out. All installation dimensions are in the red K-01 hull's centimetres."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from r8_cockpit_returns import Assembly, ring_on, retainer, RUBBER, ALLOY, WEAR

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"K01HelmClayOptions"))
from detail_measure import deck, frame
from k01_bridge_displays import SCREENS


class Metalwork(Assembly):
    prefix="R9 | "


DARK="Binnacle | dark microporous hard anodise"
EDGE="Binnacle | bead-blasted cut aluminium"
PAINT="K01 quadrant | graphite blue cast enamel"
INK="K01 selector | warm engraved fill"
SOLE="Pedal well | bonded charcoal phenolic grit"
FACE="Field | pore-finished service console -1"
measurements={}


def basis(deck_frame):
    o,axes=deck_frame
    c=Vector(o)
    u,v,n=map(Vector,axes)
    return lambda x,y,z: c+x*u+y*v+z*n


def top_hit(obj,p,direction):
    ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=ob.matrix_world.inverted()
    result,hit,_,_=ob.ray_cast(inv@p,inv.to_3x3()@direction)
    if not result:
        raise ValueError(f"{obj.name} lacks a mounting face at {tuple(p)}")
    return ob.matrix_world@hit


def pad(g,name,P,x,y,w,h,r,levels,materials,slots):
    rows=[ring_on(P,x,y,w*scale,h*scale,r*scale,z) for scale,z in levels]
    return g.loft(name,rows,materials,slots,radius=.025)


def bar(g,name,P,x1,x2,y,profile,mats,slots=None):
    # Terminal stations taper into small radiused impact stops. The cross-section
    # carries the same return and bent hem throughout its length.
    rows=[]
    for t,depth in ((0,.40),(.009,.77),(.026,1),(.11,1),(.5,1),(.89,1),(.974,1),(.991,.77),(1,.40)):
        rows.append([P(x1+(x2-x1)*t,y+v*depth,z*depth) for v,z in profile])
    return g.loft(name,rows,mats,slots,radius=.055)


def instrument_frames():
    g=Metalwork("Instrument suspension and lighting baffles")
    specs=[]
    for role,(xyz,w,h,ow,oh,yaw,rake,*_) in SCREENS.items():
        a,b=map(math.radians,(yaw,rake))
        u=Vector((-math.sin(a),-math.cos(a),0))
        v=Vector((math.cos(a)*math.sin(b),-math.sin(a)*math.sin(b),math.cos(b)))
        P=basis((xyz,(u,v,u.cross(v).normalized())))
        specs.append((role,P,w,h,ow,oh))
    for role,n in (("systems","mfd-1-systems"),("navigation","mfd-2-nav")):
        ob=bpy.data.objects[n]
        o,axes=frame(ob)
        pts=[(ob.matrix_world@v.co-Vector(o)) for v in ob.data.vertices]
        w=max(p.dot(Vector(axes[0])) for p in pts)*2
        h=max(p.dot(Vector(axes[1])) for p in pts)*2
        specs.append((role,basis((o,axes)),w,h,w+5.2,h+4.6))
    for role,P,w,h,ow,oh in specs:
        # The lower bridge lands on the narrow opaque casing and passes underneath
        # its belly. The two fixing corners of each existing frame remain accessible.
        cy=-h/2-1.45
        width=w*.88
        bar(g,role+" recessed lower support extrusion",P,-width/2,width/2,cy,
            ((.42,-.72),(.42,.10),(.31,.43),(.13,.58),(-.34,.54),(-.62,.31),
             (-.62,-.19),(-.40,-.27),(-.35,.07),(-.05,.11),(.12,-.13),(.11,-.73)),[DARK])
        for s in (-1,1):
            x=s*width*.36
            pad(g,role+" replaceable load shoe",P,x,cy-.34,4.8,1.25,.54,
                [(1,-.56),(1,.05),(.91,.42),(.84,.52)],[ALLOY,EDGE],[0,0,1])
        measurements[role+" LCD clearance at bottom support"]=round(-h/2-cy-.42,3)
    # The central brow is matte; only the undersides of the two end shields have
    # a bare-metal folded seam. The back of the hood beds on the cast housing.
    for role,P,w,h,ow,oh in specs[:2]:
        for s in (-1,1):
            anchor=s*(w*.5+1.55)
            points=((-1.35,-.65),(-.20,-.65),(.66,-.28),(.70,.4),(.33,.68),(-.38,.55),(-1.35,.34))
            rows=[]
            for j in range(19):
                t=j/18
                y=h/2-4.6+4.5*t
                rows.append([P(anchor+s*x,y,z*(.31+.69*t)) for x,z in points])
            g.loft(role+" brow cheek turned under seat",rows,[DARK],radius=.055)
    return g


def controls():
    g=Metalwork("Hand controls and replaceable switch decks")
    for side,label in ((-1,"port"),(1,"starboard")):
        hull=basis(deck(side))
        target=bpy.data.objects["Switch shelf | common punched face"+("" if side==-1 else ".001")]
        def bank(x,y,z):
            p=hull(x,y,155)
            return top_hit(target,p,Vector((0,0,-1)))+Vector((0,0,z))
        # Limits set by the original five switches on 6.6 cm pitch. The folded
        # guides bracket the moving paddles, not the indicator windows or legends.
        for u in (-16.4,3.30,16.4):
            rows=[]
            for v,depth,height in ((43.1,.24,.09),(43.5,.64,.48),(44.2,.72,1.08),(45.1,.64,1.40),
                                   (46.4,.53,1.47),(47.2,.47,1.35),(47.9,.41,.68),(48.15,.23,.10)):
                rows.append([bank(u+du*depth,v,h*height) for du,h in
                             ((-1,-.13),(-1,.07),(-.70,.50),(-.52,.85),(-.26,1),(.26,1),
                              (.52,.85),(.70,.50),(1,.07),(1,-.13))])
            g.loft(label+" guarded switch bank, rounded finger divider",rows,[DARK],radius=.045)
    l=basis(deck(-1))
    def plane(x,y,z):return l(x,y,118.22+z)
    # The two pre-existing measuring sockets get hinged spill covers. In the
    # installed parked pose the contact sleeve remains visible through the side cut.
    for y in (10.7,17.):
        rows=[]
        for j in range(23):
            a=math.radians(-70+310*j/22)
            rows.append([plane(-4.4+r*math.cos(a),y+r*math.sin(a),z) for r,z in
                         ((1.35,-.13),(1.61,-.10),(1.70,.13),(1.64,.59),(1.52,.74),
                          (1.41,.70),(1.37,.40),(1.35,.19))])
        g.loft("power test socket impact collar with probe entry",rows,[ALLOY],radius=.03)
    r=basis(deck(1))
    plate=bpy.data.objects["Navigation well | machined wheel deck"]
    def nav(u,v,z):
        q=top_hit(plate,r(u,v,145),Vector((0,0,-1)))
        return q+Vector((0,0,z))
    # Cast crescent guards one side of the wheel; the pilot's thumb approaches
    # from the seat-facing side. Actual wheel outside radius is 4.15 cm.
    rows=[]
    for j in range(49):
        t=j/48
        a=math.radians(-8+121*t)
        ease=min(1.,.12+6*t,.12+6*(1-t))
        rows.append([nav(4+rad*math.cos(a),6+rad*math.sin(a),z*ease) for rad,z in
                     ((4.75,-.09),(5.58,-.09),(5.60,.14),(5.42,.31),(5.20,.65),
                      (5.03,.72),(4.87,.69),(4.76,.42))])
    g.loft("range encoder cast thumb fence",rows,[PAINT],radius=.035)
    # A labyrinth boot bead and retaining ring actually follow the gimbal. The moving
    # shaft remains free inside the clear opening, with the fixed bosses left exposed.
    mount=bpy.data.objects["Sidestick | gimbal mounting block"]
    def socket(x,y,z):
        q=top_hit(mount,Vector((x,y,105)),Vector((0,0,-1)))
        return q+Vector((0,0,z))
    hoops=[ring_on(socket,738.53,-33.5,w,h,r,z) for w,h,r,z in
           ((9.5,7.9,2.4,-.09),(9.5,7.9,2.4,.11),(9.22,7.62,2.3,.29),(8.73,7.13,2.12,.30),
            (8.62,7.02,2.03,.18),(8.64,7.03,2.03,-.08))]
    g.loft("sidestick lower bellows retaining band",hoops,[ALLOY,EDGE,RUBBER],[0,0,1,0,2],caps=False)
    return g


def pedal_cover():
    g=Metalwork("Pedal deck service hatch")
    P=lambda x,y,z:Vector((x,y,37.40+z))
    # The old ribs terminate inside the end radii and the two original screws become
    # the tool points in the cover. The top spans both ribs rather than leaving tips.
    pad(g,"pedal box centre harness cover and bed gasket",P,807,0,64,10.75,3.65,
        [(1,-.08),(1,.13),(.991,.25),(.975,.42),(.951,.52)],[RUBBER,ALLOY,SOLE],[0,0,1,2])
    for x in (779.8,834.15):
        retainer(g,"recessed service cover stud",P,x,0,.54,.74)
    for y in (-3.18,3.18):
        bar(g,"embossed guide at boot-facing edge",P,782.1,832.,y,
            ((-.64,.44),(-.57,.54),(-.28,.72),(.12,.74),(.52,.58),(.64,.47),(.64,.41),(-.64,.41)),[DARK])
    return g


def build():
    lamp=bpy.data.objects["Footwell lamp | switchable inspection strip"]
    lamp.data.size_y=3.5
    return instrument_frames(),controls(),pedal_cover()
