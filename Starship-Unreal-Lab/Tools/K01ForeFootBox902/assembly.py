"""A box-strut and a hinged drag brace, in K-01 body centimetres."""
from pathlib import Path
import sys, math
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01ForeFootFork901'))
from model import Piece,plate,circle,pin,tube,bay,frame
OUT=bay.OUT.parent/HERE.name
MAIN_X=534.; MAIN_Y=191.; BRACE_X=595.; Z=-46.6
ANKLE=28.; HEEL=38.; ARM=75.; LINK=80.
def phase(v,low,high):
    t=np.clip((v-low)/(high-low),0,1)
    return t*t*(3-2*t)
def motion(land):
    t=phase(land,.22,1.)
    root=np.array([BRACE_X,Z]);target=np.array([445+HEEL,-152.])
    d=target-root;span=np.linalg.norm(d);unit=d/span
    h=(ARM**2-LINK**2+span**2)/(2*span)
    down=root+h*unit-math.sqrt(ARM**2-h*h)*np.array([-unit[1],unit[0]])
    a0=math.atan2(*(down-root)[::-1])%math.tau;b0=math.atan2(*(target-down)[::-1])
    a=math.pi+(a0-math.pi)*t**4;b=b0*t
    knee=root+ARM*np.array([math.cos(a),math.sin(a)])
    heel=knee+LINK*np.array([math.cos(b),math.sin(b)])
    sole=heel-[HEEL,0];ankle=sole+[ANKLE,0];base=np.array([MAIN_X,Z])
    axis=ankle-base;length=np.linalg.norm(axis);unit=axis/length
    sleeve=frame(base,ankle);q=2.+(length-56.)*.66
    def at(pt):return sleeve[0],np.array([pt[0],0,pt[1]])
    parts={'Mount':(np.eye(3),np.zeros(3)),'Box':sleeve,'Slide':at(base+unit*q),'Shock':at(ankle),
           'DragUpper':frame(root,knee),'DragLower':frame(knee,heel),
           'Shoe':(np.eye(3),np.array([sole[0],0,sole[1]]))}
    parts.update({k:v for k,v in bay.motion(land).items() if k.startswith('Door')})
    return parts

def ring(x,y,z,w,h,c):
    c=min(c,w*.58,h*.58)
    yz=[(-w+c,-h),(w-c,-h),(w,-h+c),(w,h-c),(w-c,h),(-w+c,h),(-w,h-c),(-w,-h+c)]
    return np.array([[x,y+a,z+b] for a,b in yz])
def band(o,r,s,m):
    for a in range(len(r)):
        b=(a+1)%len(r);o.poly([r[a],r[b],s[b],s[a]],m)
def section(o,shape,y,mi,bore=None):
    rings=[ring(x,y,z,w,h,c) for x,z,w,h,c in shape]
    for a,b in zip(rings,rings[1:]):band(o,a,b,mi)
    if bore:
        w,h,c=bore
        inner=[ring(r[0,0],y,0,w,h,c)[::-1] for r in (rings[0],rings[-1])]
        band(o,*inner,2);band(o,rings[-1],inner[-1][::-1],mi);band(o,inner[0][::-1],rings[0],mi)
    else:
        o.poly(rings[0][::-1],mi);o.poly(rings[-1],mi)
def block(o,x,y,z,rx,ry,rz,m):
    section(o,[(x-rx,z,ry,rz,.4),(x+rx,z,ry,rz,.4)],y,m)
def eye(o,x,y,z,r,h,slot=2,mat=2):
    plate(o,circle(x,z,r,32),[circle(x,z,slot+.15,32)],y,h,mat)
def roof(o,x,y,z,w,r):
    outline=[(-6.8,8.28),(6.8,8.28),(7.3,6.45),(5.6,-.5),(3.3,-3.8),(-3.3,-3.8),(-5.6,-.5),(-7.3,6.45)]
    plate(o,[[x+a,z+b] for a,b in outline],[circle(x,z,r+.13)],y,w,2)
def shoe_layer(o,rows,m):
    rings=[]
    for z,x,y,c in rows:
        loop=[(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]
        rings.append(np.array([[a,180+b,z] for a,b in loop]))
    for a,b in zip(rings,rings[1:]):band(o,a,b,m)
    o.poly(rings[0][::-1],m);o.poly(rings[-1],m)
def drag(o,length,y,w,h,root_r,end_r):
    # Deep rectangular links; round eyes flare out only at pivots.
    section(o,[(1,0,w-1,h-1,.85),(9,0,w,h,1.2),(length-10,0,w-.35,h-.45,1.2),(length-1,0,w-1,h-1,.85)],y,2)
    for x,r in [(0,root_r),(length,end_r)]:eye(o,x,y,0,r,2*w,2.0,2)
def build():
    p={k:Piece() for k in motion(0)}
    mount=p['Mount'];body=p['Box'];slide=p['Slide'];shock=p['Shock'];shoe=p['Shoe']
    # Two independent roof mounts. All load-bearing cheeks bolt to the ceiling.
    for y in [170.6,211.4]:roof(mount,MAIN_X,y,Z,4.0,2.45)
    for ends in [(168.33,178.0),(204.0,214.2)]:
        pin(mount,MAIN_X,Z,*ends,2.4)
    for y in (142.45,155.55):roof(mount,BRACE_X,y,Z,2.55,2.05)
    pin(mount,BRACE_X,Z,140.8,157.2,1.98)
    # Broad hollow octagonal boom with external thrust bearing, recessed inner stage.
    section(body,[(2,0,15.4,6.45,2),(9,0,16.6,7.15,2.3),(36,0,16.6,7.15,2.3),
                  (48.8,0,15.7,6.95,1.8),(51.0,0,15.5,6.7,1.65)],MAIN_Y,0,(13.0,5.75,1.2))
    for y in [175.8,206.2]:eye(body,0,y,0,5.65,4.3,2.5,0)
    section(body,[(47.7,0,15.98,7.22,1.9),(49.3,0,15.98,7.22,1.9)],MAIN_Y,2,(15.68,6.88,1.8))
    section(slide,[(-1.5,0,12.25,5.25,1.6),(6.,0,12.55,5.42,1.6),(38.2,0,12.4,5.3,1.5),
                   (46.0,0,11.6,5.0,1.35)],MAIN_Y,0,(5.25,4.41,.95))
    tube(slide,[44.2,MAIN_Y,0],[46.7,MAIN_Y,0],4.85,4.03,2)
    tube(shock,[-40.5,MAIN_Y,0],[-4.7,MAIN_Y,0],3.84,1.25,1)
    section(shock,[(-7.1,0,4.55,4.3,1.3),(-5,0,6.55,4.55,1.5),(-.4,0,7.,4.45,1.5)],MAIN_Y,2)
    eye(shock,0,MAIN_Y,0,4.6,15,2.6,1)
    # Ankle towers and a long heel gusset spread the axle load across the pad.
    shoe_layer(shoe,[(-11.5,39.7,31.,5),(-10.9,40.5,31.7,4.8),(-9.9,40.6,31.8,4.8)],3)
    shoe_layer(shoe,[(-9.87,40.6,31.75,4.8),(-9.,41.,32.,4.8),(-8.2,40.6,31.6,4.8),(-7.95,39.5,30.5,4.6)],2)
    bearing_poly=[(-33,-7.8),(-23,-5.85),(-1,-4.9),(18,-.65),(23.1,3.35),(27.6,4.7),(30.7,4.0),(33.3,.5),(36.2,-4.65),(39.1,-7.95),(-33,-8.22)]
    for y in (170.6,211.0):
        plate(shoe,bearing_poly,[circle(ANKLE,0,2.7)],y,3.65,0)
        eye(shoe,ANKLE,y,0,4.05,4.1,2.6,2)
    pin(shoe,ANKLE,0,167.85,213.75,2.45)
    # Drag brace lies beside the boom with a visible folding knee.
    top=p['DragUpper'];low=p['DragLower']
    drag(top,ARM,149.,4.45,4.3,4.4,4.3)
    drag(low,LINK,163.30,4.7,4.1,4.25,3.5)
    pin(top,ARM,0,144.0,169.0,1.93)
    plate(shoe,[(15,-8.2),(20,-6.35),(30,-4.85),(35.1,1.8),(38,3.0),(40.,2.0),(40.5,-7.2),(38,-8.25)],
          [circle(HEEL,0,2.16)],170.6,3.1,2)
    pin(shoe,HEEL,0,158.15,172.6,1.95)
    src=np.load(bay.OUT/'groups.npz')
    for k in ('DoorIn','DoorOut'):p[k].tris=list(src[k]);p[k].mat=[4]*len(src[k])
    return {k:(np.asarray(g.tris),np.asarray(g.mat)) for k,g in p.items()}
