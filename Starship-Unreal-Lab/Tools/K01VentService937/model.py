"""Serviceable keyed drive cartridge and visible mounting details. Ship-local centimetres."""
from pathlib import Path
import sys,json
import numpy as np
from math import sin,cos,pi
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ServiceLadder930 import geometry as g
io=g.io; ev=here.parents[1]/'Automation/Evidence'
prev=ev/'K01VentBay936/model'
out=ev/here.name/'model';out.mkdir(exist_ok=True,parents=True);io.HERE=out
rig=json.loads((prev/'rig.json').read_bytes())
old=json.loads((prev/'manifest.json').read_bytes())['parts']
iv,dk,gr,metal,sage,amber=range(6)
parts={};pivots={}
def slab(m,c,sz,s,r=.4,b=.18):g.slab(m,c,sz,s,r,b,axis=2)
def tube(m,a,b,r,s,n=16,r2=None):g.tube(m,a,b,r,s,n,r2)
def ring(m,c,direction,outer,inner,depth,s):
    u=np.array(direction,float);u/=np.linalg.norm(u)
    v=np.cross(u,np.eye(3)[np.argmin(abs(u))]);v/=np.linalg.norm(v);w=np.cross(u,v);c=np.array(c)
    rr=np.array([v*cos(a)+w*sin(a) for a in np.arange(32)*2*pi/32])
    a=c+rr*outer;b=c+rr*inner
    for i in range(32):
        j=(i+1)%32
        g.face(m,[a[i],a[j],b[j],b[i]],u,s)
        g.face(m,[a[i]-depth*u,a[j]-depth*u,a[j],a[i]],rr[i]+rr[j],s)
        g.face(m,[b[i],b[j],b[j]-depth*u,b[i]-depth*u],-rr[i]-rr[j],s)
def screw(m,x,y,z,r=.53):
    ring(m,(x,y,z+.05),(0,0,1),r*1.27,r*.85,.25,dk)
    tube(m,(x,y,z-.13),(x,y,z+.11),r,metal,16)
    slab(m,(x,y,z+.126),(1.14*r,.2,.045),gr,.06,.018)
def normal(v):return v/np.linalg.norm(v)
def tri(m,verts,s):
    p=np.array(verts);g.face(m,p,np.cross(p[1]-p[0],p[2]-p[0]),s)
def export(suffix,m,pivot,prior=None):
    indices=sorted(set(m.slots));m.slots=[indices.index(s) for s in m.slots]
    mats={list(g.MATERIALS)[i]:list(g.MATERIALS.values())[i] for i in indices}
    io.ASSET='/Game/K01Vent936' if prior else '/Game/K01VentService937'
    name='SM_K01_Vent'+('936' if prior else '937')+suffix
    io.ORIGINS[name]=np.array(pivot,float)
    parts[name]=io.register(name,m,mats,['UVMap','UV1'],prior,{'sourcePivotCm':list(pivot)})
    if not prior:pivots[suffix]=list(pivot)
def restore(suffix):
    name='SM_K01_Vent936'+suffix;r=old[name]
    m=io.read_surface(io.source.batch_models(prev/r['fbx'],{name})[name],100,np.array(r['pivotCm']))
    m.slots=[list(g.MATERIALS).index(list(r['slotAssets'])[i]) for i in m.slots]
    return m,r
tray,tr=restore('Tray');motor,mr=restore('Motor');rock,rr=restore('Rotor')
# Match the 936 pedestal exactly. The old top acts as the floor of the new socket.
Z=rig['hinge'][2]-1.3+(-66+85)*(-.0145556)+(-233+180)*((rig['hinge'][2]-1.3-(rig['latch'][2]-2.4))/63)-17.2+4.7
X,Y=-66.,-222.
def loc(x,y,z):return (X+x,Y+y,Z+z)
def box(m,x,y,z,l,w,h,s,r=.45):slab(m,loc(x,y,z),(l,w,h),s,r)
# Cable entry stays with the receptacle during withdrawal. Two sealed elbows feed its sidewall.
slab(tray,loc(0,-.3,-1.6),(21.5,18,3.15),gr,1.6)
slab(tray,loc(0,-.3,-3.85),(18,15,2.05),sage,1.3)
for yy in (-4.,2.):
    a=np.array(loc(7.,yy,-.75))
    for dx,length,r,s,n in [(0,1.65,1.38,gr,6),(1.65,.75,1.20,metal,12),(2.4,1.15,.95,dk,16)]:
        tube(tray,a+[dx,0,0],a+[dx+length,0,0],r,s,n)
    start=a+[3.5,0,0];end=a+[5.2,-1.5,0]
    tube(tray,start,end,.75,dk,16)
    tube(tray,end,(-53 if yy<0 else -49,a[1]-5,308.4),.75,dk,16)
# Four-sided socket, rubber seat, keyed locating tongue and two blind-mate receptacles.
box(tray,0,0,.47,16.5,13.6,.86,gr,1.2)
for x in (-7.55,7.55):box(tray,x,.1,1.55,1.30,13.3,2.35,sage)
for yy in (-6.02,6.22):box(tray,0,yy,1.45,14,1.05,2.10,gr)
box(tray,-6,3.9,1.80,1.15,1.8,1.8,metal)
for xx in (-2.9,2.9):
    box(tray,xx,-.4,.98,3.5,5,.46,dk)
    for dx in (-1.18,1.18):box(tray,xx+dx,-.4,1.63,.63,4.9,1.48,gr)
    for dy in (-2.10,2.10):box(tray,xx,-.4+dy,1.63,2.25,.58,1.48,gr)
    for dx in (-.75,.75):box(tray,xx+dx,-.4,1.85,.22,2.8,.4,amber,.08)
# Cassette, clipped end caps, flank heat ribs, and a low bridge grip with open finger clearance.
cart=io.Surface()
box(cart,0,0,3.55,15.0,12.4,.95,dk,1.15)
box(cart,0,0,5.10,14.65,11.65,4.1,gr,1.35)
for xx in (-6.55,6.55):
    box(cart,xx,0,6.16,1.75,11.9,2.15,sage,.78)
    for yy in (-3.85,3.85):screw(cart,X+xx,Y+yy,Z+7.26,.50)
for yy in (-4.5,-2.9,2.9,4.5):box(cart,0,yy,7.14,9.6,.5,.43,gr,.19)
for xx in (-4.3,4.3):box(cart,xx,0,7.7,1.1,1.7,2.35,metal,.4)
box(cart,0,0,8.80,9.7,1.8,.80,sage,.65)
box(cart,-.9,-6.95,3.50,4.5,2.25,.92,metal,.40)
for xx in (-2.9,2.9):
    box(cart,xx,-.4,2.26,.80,3.05,1.85,amber,.13)
# Offset guide shoe mates to the fixed tongue; a split shoe leaves the key channel open.
for yy in (2.40,5.22):box(cart,-5.93,yy,2.75,1.25,.65,1.0,sage,.2)
for xx in (4.0,4.9):box(cart,xx,1.7,7.21,.32,1.3,.14,iv,.10)
# Thumb latch retracts toward the player. Its broad nose overlaps the cartridge lug only in the locked pose.
slide=io.Surface()
box(slide,-.9,-8.35,4.35,5.35,4.3,.70,metal,.38)
box(slide,-.9,-9.78,4.8,5.25,1.6,1.2,amber,.40)
for xx in (-2,-.9,.2):box(slide,xx,-9.78,5.44,.22,1.05,.18,gr,.06)
for xx in (-4.13,2.34):box(tray,xx,-10.25,2.92,1.0,4.4,3.65,gr)
# Rotary disconnect is deliberately separate from the release; witness marks are on its stationary bezel.
switch=io.Surface();switch_p=loc(-15.,1.2,.65)
sx,sy,sz=switch_p
tube(tray,(sx,sy,sz-4.8),(sx,sy,sz),3.75,gr,30)
ring(tray,(sx,sy,sz+.12),(0,0,1),3.75,2.54,.48,metal)
for dx,dy in [(0,2.9),(2.9,0)]:slab(tray,(sx+dx,sy+dy,sz+.18),(.63,.72,.13),iv,.12)
tube(switch,(sx,sy,sz+.05),(sx,sy,sz+.78),2.49,dk,24)
slab(switch,(sx,sy,sz+1.38),(1.5,4.85,1.55),amber,.64)
slab(switch,(sx,sy+1.72,sz+2.17),(.68,.84,.10),iv,.15)
# Cast drive barrel, machined faceted gland, retained trunnion and stroke witness.
P=np.array(rig['motorPin']);B=np.array(rig['rodPin']);D=normal(B-P)
side=normal(np.cross(D,[0,0,1.]));up=normal(np.cross(side,D))
def barrel(t):return P+t*D
for t in (5.8,13.55):ring(motor,barrel(t),D,5.48,4.95,.52,metal)
for a in (-.98,-.36,.42,1.0):
    r=up*cos(a)+side*sin(a)
    tube(motor,barrel(6.2)+r*5.05,barrel(12.85)+r*5.05,.46,gr,12)
tube(motor,barrel(16.25),barrel(17.),4.95,sage,8)
ring(motor,barrel(18.22),D,3.15,1.81,.42,metal)
for sign in (-1,1):
    ring(motor,P+side*sign*5.6,side*sign,2.25,1.33,.65,metal)
# A retaining cap and witness notch on the positive-X face remain readable from above.
O=np.array(rig['shaft']);axis=np.array(rig['shaftAxis'])
ring(rock,O+axis*2.80,axis,2.58,1.42,.36,gr)
tube(rock,O+axis*2.6,O+axis*3.2,1.36,metal,6)
tri(rock,[O+axis*3.21+[0,-.62,.34],O+axis*3.21+[0,.53,.39],O+axis*3.21+[0,.50,.68]],amber)
for suffix,m,r in [('Tray',tray,tr),('Motor',motor,mr),('Rotor',rock,rr)]:
    export(suffix,m,r['pivotCm'],r['sha256'])
for suffix,m,c in [('Cartridge',cart,loc(0,0,0)),('Thumb',slide,loc(-.9,-8.35,4.35)),('Disconnect',switch,switch_p)]:export(suffix,m,c)
(out/'manifest.json').write_text(json.dumps({'parts':parts},indent=2))
(out/'mounts.json').write_text(json.dumps(pivots,indent=2))
print('case top',Z+9.20,'parts',[(k,v['triangles']) for k,v in parts.items()])

