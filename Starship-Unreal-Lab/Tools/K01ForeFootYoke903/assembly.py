"""K-01 A: drop trunnions, a boxed fork with an exposed damper, and a telescoping drag stay."""
from pathlib import Path
import sys, math
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootBox902 import assembly as old
from K01ForeFootBox902.assembly import Piece, plate, eye, circle, pin, tube, roof, section, shoe_layer, frame, bay
OUT=old.OUT.parent/HERE.name
ANKLE=-30.; HEEL=40.; MAIN_Y=192.
NAMES=['Mount','Carrier','Box','Fork','RearCarrier','Brace','BraceSlide','Shoe','Rocker','SlideBlock','DoorIn','DoorOut']
def turn(r,a,length):
    return r+length*np.array([math.cos(a),math.sin(a)])
def motion(land):
    t=old.phase(land,.22,1.)
    sole=old.motion(land)['Shoe'][1][[0,2]];ank=sole+[ANKLE,0];heel=sole+[HEEL,0]
    f=np.array([548.,-46.6]);r=np.array([586.,-46.6])
    a=turn(f,math.radians(-135)*t,55);b=turn(r,math.pi+math.radians(75)*t*t,51)
    main=frame(a,ank);rear=frame(b,heel)
    shifted=lambda rot,pt:(rot,np.array([pt[0],0.,pt[1]]))
    p=dict(Mount=(np.eye(3),np.zeros(3)),Carrier=frame(f,a),Box=main,Fork=shifted(main[0],ank),
           RearCarrier=frame(r,b),Brace=rear,BraceSlide=shifted(rear[0],heel),Shoe=shifted(np.eye(3),sole))
    top=(p['Fork'][0]@np.array([-32.,0,0])+p['Fork'][1])[[0,2]]
    rail_z=sole[1]-3.9
    run=math.sqrt(32.5**2-(top[1]-rail_z)**2)
    block=np.array([top[0]+run,rail_z])
    p['Rocker']=frame(top,block);p['SlideBlock']=shifted(np.eye(3),block)
    p.update({k:v for k,v in bay.motion(land).items() if k.startswith('Door')})
    for k,sgn in [('DoorIn',1),('DoorOut',-1)]:
        a=math.radians(-sgn*92)*old.phase(land,0,.22);co,si=math.cos(a),math.sin(a)
        p[k]=(np.array([[1,0,0],[0,co,-si],[0,si,co]]),p[k][1])
    return p
def slotted_box(g,shape,y):
    # The centre guide opens toward the shoe. Real lips join both skins.
    def loop(x,z,w,h,c):
        pts=[(-10.85,h),(-w+c,h),(-w,h-c),(-w,-h+c),(-w+c,-h),(w-c,-h),(w,-h+c),(w,h-c),(w-c,h),(10.85,h)]
        return np.array([[x,y+a,z+b] for a,b in pts])
    sections=[]
    for x,z,w,h,c in shape:
        ext=loop(x,z,w,h,c)
        inn=loop(x,0,17.18,6.56,.6)
        sections.append(np.concatenate([ext,inn[::-1]]))
    for a,b in zip(sections,sections[1:]):old.band(g,a,b,0)
    for index,cap in [(0,sections[0]),(-1,sections[-1])]:
        for i in range(9):
            face=[cap[i],cap[i+1],cap[18-i],cap[19-i]]
            g.poly(face[::-1] if index==0 else face,0)
def web(g,profile,y,width,holes=(),slot=0):
    plate(g,profile,[circle(x,0,r,32) for x,r in holes],y,width,slot)
def carrier(g,length,ys,width,metal):
    # Each outboard cheek necks into a concentric boss at both ends.
    silhouette=[(-4.8,-2),(-3.5,-4.3),(1,-5.4),(length*.32,-7.2),(length-7,-6.2),
                (length+1,-4.9),(length+4.5,-2),(length+4.8,1.6),(length+2.5,4.3),
                (length-3,5.4),(length*.32,6.5),(1,5.3),(-3.7,3.9)]
    for y in ys:
        web(g,silhouette,y,width,[(0,2.8),(length,3.12)],metal)
        eye(g,length,y,0,4.8,width+.4,3.04,metal)
def build():
    p={k:Piece() for k in NAMES};mount=p['Mount'];c=p['Carrier'];box=p['Box'];fork=p['Fork'];shoe=p['Shoe']
    for y in (166.9,220.45):roof(mount,548,y,-46.6,2.5,2.7)
    for a,b in [(165.28,172.32),(212.95,221.94)]:pin(mount,548,-46.6,a,b,2.50)
    for y in (141.7,161.9):roof(mount,586,y,-46.6,2.5,2.55)
    for a,b in [(140.25,146.3),(157.0,163.32)]:pin(mount,586,-46.6,a,b,2.35)
    carrier(c,55,(170.55,215.0),3.35,2)
    for a,b in ((168.62,178.1),(205.5,216.95)):pin(c,55,0,a,b,2.88)
    # A broad continuous housing with a raked mouth. The two lower cheeks
    # enter the actual hollow section, leaving the polished central rod visible.
    slotted_box(box,[(2.9,0,18.35,6.9,1.55),(7.8,0,19.4,7.62,1.65),(43.,0,19.4,7.62,1.65),
                 (50.,0,18.95,7.44,1.55),(61.5,0,18.15,7.10,1.35)],MAIN_Y)
    for y in (176.2,207.8):eye(box,0,y,0,5.7,5.5,3.,0)
    # Cylinder gland is fixed inside the upper housing, with its own bore.
    tube(box,[10,MAIN_Y,0],[58.1,MAIN_Y,0],6.02,4.60,2)
    tube(box,[57,MAIN_Y,0],[59.9,MAIN_Y,0],6.12,4.60,1)
    for y in (MAIN_Y-12.5,MAIN_Y+12.5):
        profile=[(-60,-4.9),(-54.2,-5.68),(-29,-5.96),(-12,-5.8),(-4,-5.8),(1.8,-5.5),
                 (5,-3.2),(5.65,0),(4.85,3.2),(2.,5.55),(-7,5.92),(-28,5.93),(-53.8,5.7),(-60,4.7)]
        web(fork,profile,y,7.8,[(0,2.95),(-32,1.62)])
        eye(fork,0,y,0,5.5,8.02,2.93,0)
    tube(fork,[-60.5,MAIN_Y,0],[-5.4,MAIN_Y,0],4.36,.8,1)
    eye(fork,0,MAIN_Y,0,5.64,12.0,2.95,2)
    section(fork,[(-8.8,0,4.05,3.7,1.1),(-4.3,0,5.6,4.1,1.2)],MAIN_Y,2)
    # The rear stay telescopes only in length. Two real rails on the rotating
    # rear hanger leave room for the brace and its bearings when folded.
    rear=p['RearCarrier'];carrier(rear,51,(144.95,158.7),3.0,2)
    for a,b in [(143.2,149.15),(154.55,160.42)]:pin(rear,51,0,a,b,2.80)
    out=p['Brace'];inn=p['BraceSlide'];ry=151.85
    section(out,[(5.2,0,4.9,4.8,.95),(7,0,5.0,5.85,1.15),(49,0,5.0,5.65,1.1),(53.,0,4.85,5.4,1.05)],ry,2,(4.02,4.36,.50))
    for yy in (148.0,155.7):eye(out,0,yy,0,4.9,2.35,2.95,2)
    section(inn,[(-55.5,0,3.48,3.79,.75),(-55,0,3.54,3.85,.85),(-5.,0,3.52,3.8,.75),
                 (-3.5,0,3.5,3.67,.75)],ry,0)
    eye(inn,0,ry,0,4.3,7.45,2.47,2)
    shoe_layer(shoe,[(-11.5,43.8,34.35,5.8),(-10.8,44.55,34.9,5.4),(-10.12,44.65,35.,5.3)],3)
    shoe_layer(shoe,[(-10.12,44.65,35.,5.3),(-9.55,44.85,35.1,5.3),(-8.45,44.55,34.85,5.1),(-7.98,43.1,33.55,5.05)],2)
    fore=[(-37.4,-8.2),(-35.4,-6.45),(-32,-3.65),(-28,3.7),(-26,4.85),(-23.5,5.1),(-20.7,3.8),
          (-17.5,-.65),(-9,-3.4),(12,-6.75),(31,-7.96),(31,-8.23)]
    for y in (164.45,217.8):
        web(shoe,[(x-6 if x<0 else x,z) for x,z in fore],y,2.2,[(ANKLE,2.98)],0)
        eye(shoe,ANKLE,y,0,4.6,2.3,2.94,2)
    # Outboard ankle cheek grows from a cast toe flange with a bevel into the pad.
    webs=[(-40,1.1),(-33,3.9),(-13,3.9),(7,1.0)]
    bars=[]
    for x,w in webs:
        bars.append(np.array([[x,211.5,-9.45],[x,215.7+w*.82,-9.45],[x,215.8+w*.85,-8.6],
                              [x,215.0+w,-8.1],[x,211.5,-7.92]]))
    for a,b in zip(bars,bars[1:]):old.band(shoe,a,b,0)
    shoe.poly(bars[0][::-1],0);shoe.poly(bars[-1],0)
    pin(shoe,ANKLE,0,162.95,219.25,2.72)
    heel=[(4,-8.24),(12,-6.9),(27,-4.4),(33,-.8),(35.6,3.45),(38,4),(40.7,3.2),(42.5,-1.1),(43.25,-7.96),(41,-8.25)]
    for y in (145.1,159.0):web(shoe,[(x+2,z) for x,z in heel],y,2.5,[(HEEL,2.50)],2)
    pin(shoe,HEEL,0,143.6,160.45,2.21)
    # A folding ankle saddle carries the heel of the clevis into two runners.
    # Its floating end slides on the pad as the leg rotates; the actual cross
    # pins sit in bored cheeks, clear of the chrome piston in the centre.
    rock=p['Rocker'];runner=p['SlideBlock']
    for ry,side in [(184.65,-1),(199.35,1)]:
        outline=[(-2.8,-1.4),(-1.4,-2.9),(2,-3.15),(9,-3.2),(25,-2.15),(31,-2.2),
                 (33.4,-1.9),(34.65,-.6),(34.6,.93),(33.1,2.05),(30.5,2.25),
                 (25,2.15),(9,3.5),(2.0,3.55),(-1.75,2.75),(-2.85,1.1)]
        web(rock,outline,ry,1.86,[(0,1.61),(32.5,1.26)],0)
        y1,y2=sorted([ry-side*1.0, ry+side*8.25])
        pin(fork,-32,0,y1,y2,1.42)
        # Paired runners captive on the foot, with the rocker between their cheeks.
        for offset in (-1.63,1.63):
            web(runner,[(-2.75,-2.6),(3,-2.6),(2.5,.55),(1.4,1.5),(-1,1.65),(-2.6,.55)],
                ry+offset,.85,[(0,1.29)],2)
        pin(runner,0,0,ry-2.26,ry+2.26,1.13)
        section(runner,[(-3.4,-2.67,2.17,.36,.15),(3.4,-2.67,2.17,.36,.15)],ry,1)
        section(shoe,[(10,-7.59,3.0,.56,.2),(37.8,-7.59,3.0,.56,.2)],ry,2)
    src=np.load(bay.OUT/'groups.npz')
    for k in ('DoorIn','DoorOut'):p[k].tris=list(src[k]);p[k].mat=[4]*len(src[k])
    return {k:(np.asarray(g.tris),np.asarray(g.mat)) for k,g in p.items()}

