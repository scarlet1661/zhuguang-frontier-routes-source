"""Service bench, 5.9. All coordinates on the existing K01 hull datums, centimetres.
Workshop tools and the test article are stowed, not interactive.
The 3 frozen mounting positions, aisle and moving door leaves remain unchanged.
"""
import math
import numpy as np
from bench_mill import M, Error, solid, faces, cube, machine, measure
from manifold3d import CrossSection as C, FillRule
from bench_gear import service
from bench_press import parts, BASE, load

FASCIA='tool board starboard'
STEEL,BLACK,COAT,ENAMEL,BRASS='mat_0238','mat_0233','mat_0028','mat_0004','mat_0012'
BLUE,RUBBER,OCHRE='graphite','mat_0027','amber'

def disk(a,b,y,z,r,n=32,t=None):
    return M.cylinder(b-a,r,r if t is None else t,n).rotate((0,90,0)).translate((a,y,z))

def band(a,b,y,z,r,t,n=32):
    return disk(a,b,y,z,r,n)-disk(a-.1,b+.1,y,z,t,n)

def through(section,a,b):
    return section.extrude(b-a).transform([[0,0,1,a],[1,0,0,0],[0,1,0,0]])

def rect(u,v,w,h,r=0):
    if r==0:return C.square((w,h),True).translate((u,v))
    assert min(w,h)>2*r,(w,h,r)
    return C.square((w-2*r,h-2*r),True).offset(r,circular_segments=16).translate((u,v))

def side(a,b,y,z,w,h,r=.35):
    return through(rect(y,z,w,h,r),a,b)

def shelf(a,b,x,y,l,w,r=.5):
    return rect(x,y,l,w,r).extrude(b-a).translate((0,0,a))

def link(a,b,u,v,r,s=None):
    # Convex rolled ends along a load path on the face.
    return through((C.circle(r,16).translate(u)+C.circle(s or r,16).translate(v)).hull(),a,b)

def union(items):
    from manifold3d import OpType
    return M.batch_boolean(list(items),OpType.Add)

def seq(name,old):
    return next(k for k in old if k.endswith(' | '+name))

class Fixture:
    def __init__(self,groups):
        self.stock={n:(m,t)for n,m,t in groups[FASCIA]}
        self.changes={}
    def body(self,s):return solid(self.stock[seq(s,self.stock)][1])
    def make(self,s,mat,shape):
        assert s not in self.changes
        shape=shape.simplify(.0004)
        assert shape.status()==Error.NoError and shape.volume()>.001,(s,shape.status(),shape.volume())
        self.changes[s]=(mat,shape)
    def recut(self,s,shape,mat=None):
        name=seq(s,self.stock)
        m,_=self.stock.pop(name)
        self.make(s,mat or m,shape)
    def components(self):
        return [(n,m,t)for n,(m,t)in self.stock.items()]+[('STAND | '+n,m,faces(v))for n,(m,v)in self.changes.items()]

def jaws(f,y,z,length,size,tag):
    # Forged combination spanners: the ring hangs behind a mushroom retainer.
    # The open jaw faces down so a released tool always falls onto the mat.
    d=z-length; R=size
    ring=C.circle(R*.79,32).translate((y,z))
    broach=C.circle(R*.55,6)+C.circle(R*.55,6).rotate(30.)
    head=C.circle(R,32)-rect(0,-R*.76,R*1.24,R*1.72,.2)
    head=head.rotate(-13).translate((y,d))
    flats=rect(y,(z+d)/2,1.65,length-.6,.35)
    blank=((ring+flats+head)-broach.translate((y,z))).offset(-.11,circular_segments=16).offset(.11,circular_segments=16)
    metal=through(blank,-961.8,-960.62)
    recess=side(-960.82,-960.3,y,(z+d)/2,1.04,length-7.75,.41)
    f.make(tag+' forging','mat_0081',metal-recess)
    root=side(-964.4,-961.8,y,z,6.25,4.65,.58)
    stud=disk(-961.8,-960.1,y,z,R*.415,24)
    f.make(tag+' keyhole',RUBBER,root+stud)
    f.make(tag+' snap',BLACK,disk(-960.1,-959.42,y,z,R*.65,24,R*.56)-disk(-959.77,-959.,y,z,R*.32,6))
    # An open-front spring catches the free end under acceleration.
    high=4.6 if length<30 else 0.
    shoe=side(-964.4,-959.97,y,130+high*.5,4.8,3.2+high,.42)
    slot=side(-961.8,-959.,y,130+high*.5,2.23,4+high,.2)
    if high:shoe=shoe-side(-962.7,-959.,y,130.1,5.7,6.1,.3)
    f.make(tag+' fork',BLUE,shoe-slot)

def pliers(f,y,z):
    # Separate cheeks. The drive pin goes through both; a keeper carries the head
    # on the upper rail. Clearance between the handles is sized for a gloved grasp.
    iv=disk(-964.4,-958.61,y,z,2.55,32)
    pocket=disk(-964.4,-961.7,y,z,4.32,32)-iv
    f.make('tong rest',RUBBER,pocket)
    f.make('tong pin',BRASS,iv-disk(-958.9,-958.45,y,z,.95,8))
    for idx,s in enumerate((-1,1)):
        a=-961.7+idx*1.21; b=a+1.21; c=(a+b)*.5
        nose=C([[(.16,2),(.12,7.4),(1.55,7.4),(3.28,2.35),(2.55,-.52),(.76,-.11)]],FillRule.EvenOdd)
        if s<0:nose=nose.mirror((1,0))
        p=(y-3.28*s,z-8.24); q=(y-5.28*s,z-21.50)
        lever=link(a,b,(y,z),p,2.39,1.1)+through(nose.translate((y,z)),a,b)+disk(a,b,y,z,3.32,32)
        grip=link(c-1.42,c+1.42,p,q,1.54,1.3)
        grip+=link(c-1.57,c+1.57,(p[0]+.21*s,p[1]-.22),(p[0]-.34*s,p[1]-.91),1.68)
        keeper=side(-964.4,c+1.77,y-5.*s,130,5.12,3.2,.36)
        keeper-=side(c-1.42,c+2.4,y-5.*s,130,3.27,4,.2)
        f.make('tong jaw '+str(idx),STEEL,lever-iv-grip)
        # Moulded finger grip with a wear-resistant palm strip.
        rib=link(c+1.23,c+1.64,(p[0]-.35*s,p[1]-2.4),(q[0]+.22*s,q[1]+1.44),.78,.56)
        f.make('tong palm '+str(idx),BLUE,grip-rib)
        f.make('tong insulator '+str(idx),OCHRE,rib)
        f.make('tong keeper '+str(idx),COAT,keeper-rib-grip)

def driver(f,y,z):
    # Hanging with a pilot shoulder, upper hook, and the end in an open cup.
    x=-961.52
    def cyl(r,lo,hi,n=24,t=None):
        return M.cylinder(hi-lo,r,r if t is None else t,n).translate((x,y,z+lo))
    grip=cyl(1.87,-.4,6.8,24,2.14)+cyl(2.14,6.8,9.82,24,1.65)+cyl(2.18,-1.82,-.4,24,1.87)
    cuts=[]
    for a in range(0,360,45):
        cuts.append(cyl(.53,.81,7.).translate((2.26*math.cos(math.radians(a)),2.26*math.sin(math.radians(a)),0.)))
    f.make('driver grip',BLUE,grip-union(cuts))
    f.make('driver crown',BRASS,cyl(1.65,9.82,10.54,24,1.45))
    flange=cyl(2.36,-2.65,-1.82)
    f.make('driver flange',OCHRE,flange)
    shaft=cyl(.52,-25,-5.4,12)+cyl(1.24,-5.4,-2.65,16,1.43)
    f.make('driver stem',STEEL,shaft)
    f.make('driver socket',BLACK,cyl(.77,-26.5,-25,12))
    lip=side(-964.4,-959.17,y,z-3.91,5.73,2.52,.27)
    lip-=side(x-1.57,-958.,y,z-3.91,3.14,3.,.15)
    foot=side(-964.4,-959.98,y,129.98,4.4,3.,.28)
    foot-=side(x-.85,-959.,y,130.7,1.76,3.9,.13)
    f.make('driver hanger',COAT,lip)
    f.make('driver cap',RUBBER,foot)

def tools(f):
    for i,(y,l,r)in enumerate([(-77.,33.5,3.67),(-54.,26.5,2.43)]):
        jaws(f,y,155.71,l,r,'key '+str(i))
    driver(f,-9.8,157.2)
    pliers(f,11.25,153.42)

def cartridge(f):
    """Removable transfer cartridge laid down in the tethered service tray.
    Positive axial stops either side of the motor and a pinned keeper at each land.
    The flange is capped for transport; the unused mat stays clear for work.
    """
    x=-949.; z=104.0
    tray=shelf(91.,92.05,x+.8,135.,26.6,61.4,2.1)
    lip=shelf(92.05,92.8,x+.8,135.,26.6,61.4,2.1)-shelf(92.,93.,x+.8,135.,25.5,60.3,1.57)
    # A scooped edge for getting the cartridge out of its tray.
    lip-=side(-938.,-933.,132.,93.,31.,2.8,.78)
    tray+=lip
    fast=[]
    for X in (x-9.8,x+11.32):
        for Y in (107.,163.):
            fast.append(M.cylinder(.49,1.,1.,20).translate((X,Y,91.84)))
    screws=union(fast)
    f.make('service sled',BLUE,tray-screws)
    f.make('service sled locks',BRASS,screws)
    def barrel(a,b,r,n=40,t=None):
        return M.cylinder(b-a,r,r if t is None else t,n).rotate((-90,0,0)).translate((x,a,z))
    f.make('rotor end',RUBBER,barrel(109.,110.1,5.3,32,6.9)+barrel(110.1,111.,6.9,32,7.2))
    f.make('drive bearing',STEEL,barrel(111.,111.8,7.38))
    body=barrel(111.8,137.,6.95)
    # Longitudinal fins are integrally cast. Leave one sector for a terminal box.
    ribs=[]
    for ang in range(0,360,15):
        if 35<ang<145:continue
        ribs.append(cube((6.5,118.3,-.21),(8.48,132.26,.21)).rotate((0,-ang,0)).translate((x,0.,z)))
    body+=union(ribs)
    seat=shelf(108.12,110.84,x,125.24,8.6,12.94,.96)+shelf(110.84,114.1,x,125.24,9.7,13.6,.91)
    f.make('finned motor',COAT,body-seat)
    f.make('cable box',BLUE,seat)
    cover=shelf(114.1,114.96,x,125.24,9.93,13.8,1.05)
    cover-=shelf(114.69,115.,x,125.24,7.96,11.87,.72)
    f.make('terminal lid',STEEL,cover)
    f.make('insulator',RUBBER,disk(x+4.85,x+6.72,125.24,112.38,1.46,16))
    f.make('blanking cap',BRASS,disk(x+6.72,x+8.31,125.24,112.38,1.39,6))
    f.make('joint',RUBBER,barrel(137.,137.73,7.45))
    case=barrel(137.73,139.,7.45,36,8.8)+barrel(139.,154.1,8.8,36)+barrel(154.1,156.,8.8,36,6.4)
    nozzle=disk(-949.,-940.2,146.55,z,6.69,36)
    f.make('volute',ENAMEL,case+nozzle)
    f.make('thrust ring',STEEL,barrel(156.,156.84,6.62,36)+barrel(156.84,158.,6.41,36,3.3))
    f.make('axial inlet',BLACK,barrel(158.,161.2,3.21,12)-barrel(159.,162.,2.4,12))
    f.make('port seal',RUBBER,disk(-940.2,-939.76,146.55,z,6.93,36))
    flange=band(-939.76,-938.6,146.55,z,7.11,3.96,36)
    flange+=band(-938.6,-937.2,146.55,z,4.85,3.96,36)
    bolts=[]
    for a in np.deg2rad(np.arange(0,360,45.)):
        bolts.append(disk(-938.6,-937.88,146.55+5.92*math.cos(a),z+5.92*math.sin(a),.66,6))
    f.make('port face',STEEL,flange)
    f.make('port bolt heads',BLACK,union(bolts))
    cap=disk(-939.76,-937.1,146.55,z,3.88,36)+disk(-937.1,-936.32,146.55,z,4.12,36)
    cap-=disk(-936.7,-936.,146.55,z,3.31,36)
    f.make('transport plug',OCHRE,cap)
    f.make('plug grip',RUBBER,side(-936.7,-935.6,146.55,z,1.54,6.15,.51))
    for i,y in enumerate((115.,134.7)):
        a,b=y-1.64,y+1.64
        wrap=barrel(a,b,7.94)-barrel(a-.2,b+.2,6.95)
        pad=side(x-9.44,x+9.44,y,95.44,3.48,6.78,.45)-barrel(a-.4,b+.4,7.94)
        # Form the stainless strap with a live buckle on the near side.
        pad+=shelf(92.05,93.54,x,y,20.,5.,.72)
        toggle=side(-941.51,-939.9,y,103.65,4.06,3.42,.44)
        striker=side(-939.9,-939.17,y,102.72,2.53,4.36,.51)
        f.make('roller '+str(i),RUBBER,pad)
        f.make('wrap '+str(i),'mat_0081',wrap+toggle)
        f.make('overcentre lever '+str(i),OCHRE,striker)

def supplies(f):
    for i,y in enumerate([114.,132.,150.],1):
        # Shoulder down at the actual band diameter. The clamp and saddle stay put.
        name='canister '+str(i)
        body=f.body(name)
        def cyl(a,b,r,s,n=36):
            return M.cylinder(b-a,r,s,n).translate((-955.,y,a))
        top=cyl(185.,186.44,6.95,5.35)+cyl(186.44,187.2,5.35,3.55)
        lower=body.trim_by_plane((0,0,-1),-184.3)
        shoulder=cyl(184.3,185.,6.89,6.95)+top
        f.recut(name,lower+shoulder)
        seal=cyl(187.2,187.93,3.68,3.68)
        f.make(name+' tamper ring',OCHRE if i==1 else BLUE,seal)
        cap=cyl(187.93,190.51,3.52,3.52,24)+cyl(190.51,190.98,3.52,3.21)
        grip=[]
        for a in np.deg2rad(np.arange(0.,360.,22.5)):
            grip.append(cyl(188.26,190.35,.36,.36,10).translate((3.59*math.sin(a),3.59*math.cos(a),0)))
        f.recut(name+' cap',cap-union(grip),RUBBER)
        # A moulded window recessed in the bottle wall, backed with tinted resin.
        # Trim to the real curved surface; do not project the strip into the clamps.
        groove=side(-949.31,-947.,y,169.89,2.28,9.72,1.08)
        bottle=f.changes[name][1];del f.changes[name]
        f.make(name,ENAMEL,bottle-groove)
        insert=side(-949.31,-948.57,y,169.89,2.22,9.65,1.06)
        f.make(name+' sight tube',BLUE,insert)
        f.make(name+' meniscus',OCHRE,side(-948.57,-948.38,y,166.55+i*1.13,1.38,.65,.25))
    for j,(y,wide)in enumerate([(121.,34.),(160.,36.)],1):
        case='spares case 0'+str(j)
        face=f.body(case)
        for s in (-1,1):
            yy=y+s*wide*.278
            # Recessed case latches, the middle strap still secures both halves.
            well=side(-948.02,-945.12,yy,136.1,6.65,6.82,1.13)
            face-=well
            hinge=side(-948.02,-946.55,yy,136.1,6.28,6.46,1.06)
            tab=side(-946.55,-945.46,yy,136.62,3.94,4.55,.69)
            tab-=side(-945.97,-945.15,yy,136.65,2.86,2.18,.72)
            f.make(case+' catch '+str(s),RUBBER,hinge)
            f.make(case+' paddle '+str(s),STEEL,tab)
            foot=side(-947.2,-945.8,yy,128.4,6.27,4.4,.9)
            face-=foot
            f.make(case+' relief '+str(s),BLACK,foot)
        f.recut(case,face)
    for i,(z,h)in enumerate([(76.,9.),(64.,11.),(50.,14.),(33.,19.)],1):
        # One sprung lock behind the lip. Length and visibility follow the grip opening.
        name='drawer '+str(i)+' front'
        front=f.body(name)
        lift=side(-937.8,-936.83,64.,z-1.93,46.6,1.17,.35)
        under=side(-937.8,-936.27,64.,z-1.43,46.6,.44,.14)
        f.make(name+' fold',STEEL,lift+under)
        key=side(-938.6,-937.48,82.3,z-5.48,5.88,3.17,.71)
        f.recut(name,front-key,BLUE)
        latch=side(-937.48,-937.1,82.3,z-5.48,3.08,1.31,.34)
        f.make(name+' lock',RUBBER,key)
        f.make(name+' tang',OCHRE,latch)

def parts_trays(f):
    """Sloped lids keep loose small parts in the tray in cruise. Removable
    as a unit. The angle follows the 3.5 cm return of the original wall."""
    for iz,z in enumerate((118.,144.),1):
        for iy,y in enumerate((26.5,50.5,74.5),1):
            tag='bin r%dc%d'%(iz,iy)
            d=-951.50
            # Lid top is cut on the back so it misses the undercut of the rail.
            x=-964.4; p=y-10.46
            def hip(u):return z+9.5-(u-d)*(3.5/12.9)
            x0,x1=x+.34,d-.05
            blank=M.hull_points(np.array([(u,v,hip(u)+t)for u in(x0,x1)
                 for v in(p,p+20.92) for t in (.02,.4)]))
            liner=blank-f.body(tag)
            # A removable lid has one broad over-centre catch. Captive rails
            # wrap the top edge, with no free-floating retainer.
            clasp=side(d,-950.47,y,z+7.34,5.,3.24,.44)
            f.make(tag+' cover',COAT,liner+side(-951.91,d+.18,y,z+9.3,6.42,1.25,.21)-f.body(tag)-clasp)
            f.make(tag+' retainer',RUBBER,clasp)
            f.make(tag+' tongue',BRASS if iz==1 else STEEL,side(-950.47,-949.94,y,z+7.38,3.07,1.09,.27))
            # The curvature of a pulled lip catches the task light.
            ridge=side(-952.93,-952.0,y,z+4.1,18.1,.71,.27)
            f.make(tag+' roll',STEEL,ridge-f.body(tag))


def forming(f):
    # Recess a field in each thin door. Form the edge of the sheet itself:
    # a flare at the front, a tangent landing, no stuck-on trim or extra plaque.
    def sink(x,y,z,w,h,r):
        ring=rect(y,z,w-1.35,h-1.35,r-.675)
        rim=rect(y,z,w,h,r)
        return (through(ring,x-.53,x-.49)+through(rim,x,x+.12)).hull()
    for i,y in enumerate([118.7,160.3],1):
        name='locker door '+str(i)
        leaf=f.body(name)
        leaf-=sink(-938.8,y,41.,31.5,45.,3.55)
        f.recut(name,leaf,BLUE)
        # Two quick-release pins in the rolled hinges.
        heads=[]
        Y=97.75 if i==1 else 181.15
        for z in (28.,72.):
            heads.append(M.cylinder(.49,.61,.59,12).translate((-939.,Y,z)))
        f.make(name+' hinge caps',BRASS,union(heads))
    door=f.body('power bay door')
    door-=sink(-937.8,-67.42,59.,30.7,30.,3.16)
    f.recut('power bay door',door,BLUE)
    # In the shadow behind the thigh well a heel needs room to hook the bar.
    # Leave the stock span intact and split the grip in two around the centre.
    for i,y in enumerate((-16,16)):
        bar=f.body('foot rail')
        foot=M.cylinder(20.,1.96,1.96,32).rotate((-90,0,0)).translate((-938,y-10,20.))
        for a in np.deg2rad(range(0,360,20)):
            start=(-938+2.*math.cos(a),y-10.1,20.+2.*math.sin(a))
            foot-=M.cylinder(20.2,.23,.23,10).rotate((-90,0,0)).translate(start)
        f.make('heel grip '+str(i),RUBBER,foot-bar)
    # The lid pulls on a hook above the case split. The carrying strap has
    # a different role and remains independent of the two catches.
    for j,y,w in ((1,121.,34.),(2,160.,36.)):
        for s in (-1,1):
            name='case hook '+str(j)+' '+str(s)
            Y=y+s*w*.278
            tab=side(-946.,-945.12,Y,142.62,5.38,1.93,.42)
            f.make(name,BLACK,tab)
            loop=side(-945.46,-944.93,Y,139.85,2.59,5.94,.34)
            loop-=side(-945.8,-944.54,Y,140.05,1.54,3.92,.24)
            f.make(name+' link',STEEL,loop-tab)
    # Hand lamp in the original charging cradle. The line of light is still
    # inside the physical lens, with a bumper and graphite flutes on each side.
    lamp=f.body('work light body')
    cut=union([side(-958.27,-957.7,-34.,z,4.83,.42,.175)
              for z in [134.,135.47,136.94,141.15,142.62,144.09,145.56]])
    f.recut('work light body',lamp-cut)
    film=side(-956.4,-955.98,-34.,152.6,7.26,3.35,.56)
    f.recut('work light lens',film)
    guard=side(-956.4,-955.68,-34.,152.26,8.48,4.39,.69)
    guard-=side(-957.,-955.1,-34.,152.6,7.43,3.51,.51)
    f.make('drop guard',RUBBER,guard-f.body('work light head'))
    # A stamped isolation handle and bolt circle. Keep the outer dimension of
    # the breaker guard and clear the moving side of the existing disconnect.
    lever=side(-946.6,-944.98,76.,202.,2.86,11.,.52)
    lever-=union([side(-945.35,-944.77,76.,z,1.88,.47,.16)
                  for z in (198.4,199.45,200.5,203.5,204.55,205.6)])
    f.recut('isolator lever',lever)
    sockets=union([disk(-945.,-944.77,76.,202.,.62,8)])
    f.make('isolator drive',BLACK,sockets-lever)
    rim=band(-947.9,-946.58,76.,202.,7.16,6.24,48)
    f.make('isolator seat',RUBBER,rim-f.body('breaker field'))
    for i in range(1,6):
        paddle='paddle '+str(i)
        op=f.body(paddle)
        # The whole projecting end of every paddle shares a dark grip.
        grip,back=op.split_by_plane((1,0,0),-945.94)
        f.recut(paddle,back)
        f.make(paddle+' tab',BLUE,grip)
        y=(12.,19.6,27.2,40.,47.6)[i-1]
        socket=side(-946.25,-946.07,y,209.29,3.21,1.35,.36)
        f.make(paddle+' sight',BLACK,socket-f.body('breaker '+str(i)))

def clear_deck(f):
    """Seat the vise and its under-deck crossmember inside the work envelope.
    The bonded mat has a removable mid-tone infill and a shallow magnetic
    fastener strip at the back. No obstruction of the centre or front edge."""
    for full in list(f.stock):
        name=full.rsplit(' | ',1)[1]
        if name.startswith(('vise ','keeper ','jaw countersink ')) or name=='slide hub':
            f.recut(name,f.body(name).translate((0,22,0)))
    clips=[]
    for i in range(1,5):
        name='mat corner clip %02d'%i
        c=f.body(name)
        if i<=2:
            c=c.translate((0,14,0))
            f.recut(name,c)
        clips.append(c)
    blocks=union(clips)
    x,y=-948.3,22.
    # Pressed edge and finger relief. The work surface sits in a rebate.
    mat=shelf(91.,91.58,x,y,28.2,136.,1.58)
    lip=(shelf(91.57,91.58,x,y,28.2,136.,1.58)+shelf(91.85,91.86,x,y,27.5,135.3,1.33)).hull()
    inset=shelf(91.31,91.87,x+2.52,y,20.26,130.,1.15)
    roll=(shelf(91.86,91.87,x+2.52,y,20.26,130.,1.15)+shelf(92.05,92.06,x+2.52,y,19.82,129.56,.96)).hull()
    f.make('recessed fibre pad',BLUE,inset+roll-blocks)
    slots=[]
    for i,(cy,w) in enumerate([(-31.,20.),(-5.,29.),(30.,38.),(68.,33.)]):
        pocket=(shelf(91.16,91.17,x-10.42,cy,3.84,w,1.02)+shelf(91.96,91.97,x-10.42,cy,4.52,w+.68,1.36)).hull()
        slots.append(pocket)
        f.make('magnetic tray '+str(i),BLUE,pocket^shelf(91.05,91.3,x-10.42,cy,4.9,w+1.2,.8))
    f.recut('wear mat',(mat+lip)-union(slots)-inset-blocks,RUBBER)

def graduated_bins(f):
    """Narrow trays for tall parts, wider lower bins for fittings.
    All clips, lids and pockets follow the geometry of each tray."""
    import re
    out=[]
    for k,m,t in f.components():
        hit=re.fullmatch(r'bin r([12])c([123]).*',k.rsplit(' | ',1)[-1])
        if hit:
            r,c=map(int,hit.groups())
            factor=(.79 if r==2 else .854)
            t=t.copy()
            t[:,:,1]=(t[:,:,1]-(26.5+24.*(c-1)))*factor+(37.4+20.1*(c-1))
            k='STAND | '+k.rsplit(' | ',1)[-1]
        out.append((k,m,t))
    return out

def rebuild():
    groups,retire,removed=parts()
    groups=service(machine(groups))
    f=Fixture(groups)
    clear_deck(f)
    tools(f)
    cartridge(f)
    supplies(f)
    parts_trays(f)
    forming(f)
    groups[FASCIA]=graduated_bins(f)
    return groups,retire,removed

def inspect(groups,retire,removed):
    """Closed material volume, not just overlapping bounding boxes, and a
    contact path back to one of the existing fixtures for every new part.
    The retained non-watertight original hull gets its own triangle test."""
    from bench_contacts import hits
    import json
    shapes={name:solid(t)for name,_,t in groups[FASCIA]}
    if len(shapes)!=len(groups[FASCIA]):raise ValueError('duplicate name')
    for k,v in shapes.items():
        if v.status()!=Error.NoError or v.volume()<=0:raise ValueError(('invalid',k,v.status()))
    overlaps=measure(shapes)
    names=list(shapes)
    bb=np.array([m.bounding_box()for m in shapes.values()])
    locked={k for k in shapes if not k.startswith('STAND | ')}
    contacts={}
    for i,k in enumerate(names):
        if k in locked:continue
        possible=np.maximum(bb[i,:3],bb[:,:3])-np.minimum(bb[i,3:],bb[:,3:])
        contacts[k]=[names[j]for j in np.flatnonzero(possible.max(1)<.01)
                     if j!=i and shapes[k].min_gap(shapes[names[j]],.5)<.007]
    while True:
        reached=locked|{k for k,adj in contacts.items()if locked.intersection(adj)}
        if len(locked)==len(reached):break
        locked=reached
    loose=set(shapes)-locked
    if loose or overlaps:raise ValueError((sorted(loose)[:8],overlaps[:8]))
    original=np.load(BASE/'bay.npz',allow_pickle=False)
    kept=[]
    ids=np.argsort(original['owner'],kind='stable')
    subset=original['tris'][ids]
    offsets=np.searchsorted(original['owner'][ids],np.arange(len(json.loads(str(original['names'])))+1))
    for i,v in enumerate(json.loads(str(original['names']))):
        key=v['object']
        if key.split(' | ')[0]in retire or key in removed:continue
        t=subset[offsets[i]:offsets[i+1]]
        if len(t)and np.min(t[:,:,0])<-930:kept.append((key,t.astype(float)))
    pairs=0
    for k,s in kept:
        intersect=np.minimum(s.max((0,1)),bb[:,3:])-np.maximum(s.min((0,1)),bb[:,:3])
        for j in np.flatnonzero(intersect.min(1)>.001):
            key,_,t=groups[FASCIA][j]
            b=s[(s.min(1)<=bb[j,3:]).all(1)&(s.max(1)>=bb[j,:3]).all(1)]
            for start in range(0,len(t),100):
                a=t[start:start+100]
                i,h=np.nonzero((a.min(1)[:,None]<=b.max(1)).all(2)&(a.max(1)[:,None]>=b.min(1)).all(2))
                if len(i)and(hits(a[i],b[h])is not None or hits(b[h],a[i])is not None):raise ValueError((k,key))
            pairs+=1
    return dict(newOrReworked=len(contacts),wallParts=len(shapes),intersections=len(overlaps),loose=len(loose),
                originalMeshes=len(kept),neighborTests=pairs,contactCm=.007)

def packet():
    from bench_press import g, NAMES, mesh, upright, validated_sheet, OUT, palette, inputs
    import hashlib,json
    previous=validated_sheet(2)
    baseline=load(OUT/previous['key']/'receipt.json')
    groups,retire,removed=rebuild()
    if retire!=baseline['retire'] or removed!=baseline['remove']:raise ValueError('changed replacement list')
    review=inspect(groups,retire,removed)
    # Keep the cook's exact finish table and shader settings on both versions.
    data=(OUT/previous['key']/'wall.glb').read_bytes()
    assert hashlib.sha256(data).hexdigest()==baseline['glb']
    old=json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
    gl=g.File(old['materials'])
    slots=[m['name']for m in old['materials']]
    assert sorted(slots)==sorted(baseline['materials'])
    assets={};catalog={}
    for group,items in groups.items():
        asset=NAMES[group]
        verts={}
        for name,finish,t in items:
            assert name not in catalog and finish in slots
            if group==FASCIA:
                t,n,flat,dupe=upright(t.astype(float))
                assert n>0 and not flat and not dupe,(name,n,flat,dupe)
            v,_=mesh(t.astype(float))
            assert np.isfinite(v).all() and len(t)*3==len(v)
            rows=verts.setdefault(finish,[])
            catalog[name]=[asset,finish,sum(len(p) for p in rows)//3,len(t)]
            rows.append(v)
        sections=[]
        for finish in sorted(verts):
            view=np.concatenate(verts[finish])
            sections.append((slots.index(finish),view,np.arange(len(view),dtype=np.uint32)))
        gl.attach(asset,mesh=gl.mesh(asset,sections))
        xyz=np.concatenate([t for _,_,t in items])
        spec=dict(bounds=[xyz.min((0,1)).tolist(),xyz.max((0,1)).tolist()],materials=sorted(verts),triangles=len(xyz))
        original=previous['assets'][asset]
        assert np.allclose(spec['bounds'],original['bounds']) and spec['materials']==original['materials']
        if group!=FASCIA:assert spec==original
        assets[asset]=spec
    blob=gl.bytes()
    key=hashlib.sha256(blob).hexdigest()
    return blob,assets,dict(inputs=inputs(),parent=baseline['glb'],glb=key,assets=assets,catalog=catalog,
            retire=retire,remove=removed,materials=baseline['materials'],checks=review,
            source=hashlib.sha256(open(__file__,'rb').read()).hexdigest())

def preview():
    from bench_press import g, OUT
    blob,plan,rec=packet()
    key='bench59-'+rec['glb'][:12]
    folder=OUT/key
    folder.mkdir(exist_ok=True)
    if not(folder/'wall.glb').exists():(folder/'wall.glb').write_bytes(blob)
    assert (folder/'wall.glb').read_bytes()==blob
    g.write(folder/'source.json',g.js(rec))
    g.write(OUT/'bench59-study.json',g.js(dict(glb=rec['glb'],assets=plan,key=key)))
    print(key,rec['checks'],plan['SM_BenchTask']['triangles'])

if __name__=='__main__':preview()
