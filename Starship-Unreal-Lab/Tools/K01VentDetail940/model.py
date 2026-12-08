"""Service hatch, exposed output linkage and extractable cassette, in ship centimetres."""
import json, sys
from pathlib import Path
from math import pi, sin, cos
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01ServiceLadder930 import geometry as g
io = g.io
ev = here.parents[1] / 'Automation/Evidence'
out = ev / here.name / 'model'
out.mkdir(parents=True, exist_ok=True)
dirs = [ev / case / 'model' for case in ('K01RoofService935','K01VentBay936','K01VentService937','K01VentBead939')]
rows = {k:(d,r) for d in dirs for k,r in json.loads((d/'manifest.json').read_bytes())['parts'].items()}
iv,dk,gr,met,sg,key = range(6)
parts = {}
rig=json.loads((dirs[1]/'rig.json').read_bytes())
H=np.array(rig['hinge']); C=np.array(rig['latch']); O=np.array(rig['shaft']); P=np.array(rig['motorPin']); B=np.array(rig['rodPin'])
axis=np.array(rig['shaftAxis'])
def unit(v): return v/np.linalg.norm(v)
def surface(name):
    d,r=rows[name]
    m=io.read_surface(io.source.batch_models(d/r['fbx'],{name})[name],100,np.array(r['pivotCm']))
    m.slots=[list(g.MATERIALS).index(r['slots'][s]) for s in m.slots]
    return m
def keep(m,idx):
    m.faces=list(np.asarray(m.faces)[idx]);m.slots=list(np.asarray(m.slots)[idx])
def save(name,m):
    d,r=rows[name]; ids=sorted(set(m.slots))
    mats={list(g.MATERIALS)[i]:list(g.MATERIALS.values())[i] for i in ids}
    m.slots=[ids.index(s) for s in m.slots]
    io.ORIGINS[name]=np.array(r['pivotCm']);io.HERE=out;io.ASSET=r['asset'].split('/Meshes')[0]
    parts[name]=io.register(name,m,mats,['UVMap','UV1'],r['sha256'],{'sourcePivotCm':r['pivotCm']})
def slab(m,p,sz,s,r=.5,ax=2):g.slab(m,p,sz,s,r,.18,ax)
def tube(m,a,b,r,s,n=24,r2=None):g.tube(m,a,b,r,s,n,r2)
def ring(m,c,ax,r,inside,length,s,n=32):
    ax=unit(np.asarray(ax,float));c=np.asarray(c,float)
    u=unit(np.cross(ax,np.eye(3)[np.argmin(abs(ax))]));v=np.cross(ax,u)
    vec=np.array([cos(t)*u+sin(t)*v for t in np.arange(n)*2*pi/n])
    for i in range(n):
        j=(i+1)%n
        for z,normal in [(0,ax),(length,-ax)]:
            p=c-z*ax
            g.face(m,[p+r*vec[i],p+r*vec[j],p+inside*vec[j],p+inside*vec[i]],normal,s)
        for rr,sign in [(r,1),(inside,-1)]:
            a=c+rr*vec[i];b=c+rr*vec[j]
            g.face(m,[a,b,b-length*ax,a-length*ax],sign*(vec[i]+vec[j]),s)
def circle(c,r,n=24):
    return np.array(c)+r*np.array([[cos(t),sin(t)] for t in np.arange(n)*2*pi/n])
def capsule(a,b,ra,rb):
    a,b=np.asarray(a,float),np.asarray(b,float);u=unit(b-a);v=np.array([-u[1],u[0]])
    return np.array([c+r*(u*cos(t)+v*sin(t)) for c,r,start in [(b,rb,-pi/2),(a,ra,pi/2)] for t in np.linspace(start,start+pi,17)])
def pierced(m,loops,ax,lo,hi,s,edge=None):
    # The perimeter and every bore are open loops connected through both skins.
    points=np.concatenate(loops); polys=[];pos=0
    for loop in loops:
        polys.append(list(range(pos,pos+len(loop))));pos+=len(loop)
    vertices,_,faces,_,_,owners=delaunay_2d_cdt([Vector(p) for p in points],[],polys,0,1e-6)
    for z,n in [(lo,-np.eye(3)[ax]),(hi,np.eye(3)[ax])]:
        for tri,owner in zip(faces,owners):
            if set(owner)=={0}:g.face(m,[np.insert(np.array(vertices[i]),ax,z) for i in tri],n,s)
    for j,l in enumerate(loops):
        area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,np.roll(l,-1,axis=0)))
        for a,b in zip(l,np.roll(l,-1,axis=0)):
            n=(b-a)[::-1]*[1,-1]*np.sign(area)*(1 if j==0 else -1)
            g.face(m,[np.insert(a,ax,lo),np.insert(b,ax,lo),np.insert(b,ax,hi),np.insert(a,ax,hi)],np.insert(n,ax,0),s if edge is None else edge)
def zskin(x,y):
    return H[2]-1.3+(x+85)*(-.0145556)+(y+180)*(H[2]-1.3-(C[2]-2.4))/63
# Replace the solid octagonal skin and stick-on underside bars. Preserve the real hinge barrels and faceplate.
lidname='SM_K01_Roof935Cover'
lid=surface(lidname)
assert len(lid.faces)==704
keep(lid,np.r_[0:192,544:704])
outline=np.array([[-130,-249],[-123,-256],[-47,-256],[-40,-249],[-40,-184],[-46,-178],[-124,-178],[-130,-184]],float)
centre=outline.mean(0);boundary=centre+(outline-centre)*.929
def lip(inset,level):
    pts=[]
    for i,p in enumerate(boundary):
        a=unit(p-boundary[i-1]);b=unit(boundary[(i+1)%len(boundary)]-p)
        na=np.array([-a[1],a[0]]);nb=np.array([-b[1],b[0]])
        q=p+(na+nb)*inset/(1+na@nb)
        for t in np.linspace(0,1,6):
            xy=(1-t)**2*(q-1.15*a)+2*t*(1-t)*q+t*t*(q+1.15*b)
            pts.append([*xy,zskin(*xy)+level])
    return np.array(pts)
profiles=[(.40,.85),(.16,.79),(.02,.61),(.0,.35),(.0,-.05),(.12,-.39),(.38,-.58),(.70,-.65),(1.20,-.65),(1.50,-.83),(1.63,-1.10),(1.65,-1.55),(1.88,-1.78),(2.92,-1.78),(3.22,-1.60),(3.40,-1.28),(3.60,-.96),(4.05,-.88)]
rings=[lip(*p) for p in profiles]
for i,(a,b) in enumerate(zip(rings,rings[1:])):
    for j in range(len(a)):
        k=(j+1)%len(a);n=np.cross(a[k]-a[j],b[j]-a[j])
        # Loop is CCW looking down; this section is traced from top to underside.
        g.face(lid,[a[j],a[k],b[k],b[j]],-n,[iv,sg,sg,sg,sg,sg,sg,met,sg,sg,sg,sg,sg,sg,sg,sg,sg][i])
for a,n,s in [(rings[0],[0,0,1],iv),(rings[-1],[0,0,-1],sg)]:
    for j in range(len(a)):g.face(lid,[a.mean(0),a[j],a[(j+1)%len(a)]],n,s)
# Folded hat channels terminate against the lid skin; generous swept ends keep the centre open.
for x,sgn in [(-112,1),(-54,1)]:
    sec=[]
    for t in np.linspace(0,1,23):
        y=-236+45*t;cx=x+sgn*2.2*sin(pi*t)
        fade=.07+.93*min(1,t/.12,(1-t)/.13)
        points=[(dx,zskin(cx+dx,y)-.84-d*fade) for dx,d in [(-3.1,0),(-2.75,.33),(-1.85,.43),(-1.31,1.65),(-.94,1.93),(.94,1.93),(1.31,1.65),(1.85,.43),(2.75,.33),(3.1,0)]]
        sec.append(np.array([[cx+dx,y,z] for dx,z in points]))
    for a,b in zip(sec,sec[1:]):
        for j in range(len(a)-1):
            n=np.cross(b[j]-a[j],a[j+1]-a[j]);g.face(lid,[a[j],b[j],b[j+1],a[j+1]],n,sg)
    for row,sgny in [(sec[0],-1),(sec[-1],1)]:
        for j in range(1,len(row)-1):g.face(lid,[row[0],row[j],row[j+1]],[0,sgny,0],sg)
save(lidname,lid)
# Dogs: expose the slotted yoke around the moving crank pin. It translates with the original latch bar.
dogname='SM_K01_Vent936Dogs';dog=surface(dogname)
assert len(dog.faces)==776
keep(dog,slice(0,-320))
drive=C-[0,0,3.5];zc=drive[2]-7.2
for dx in (-1.68,1.68):
    x=C[0]+dx
    pierced(dog,[capsule((-243,zc),(-242,zc+5.9),1.88,2.05),capsule((-243,zc-.1),(-243,zc+2.77),1.02,1.02)],0,x-.34,x+.34,met)
for x in (-109.,-62.):
    z=zskin(x,-250)-2.2
    toward=1 if x==-109 else -1
    ring(dog,np.array([x+toward*3.3,-242.,z]),[toward,0,0],1.66,1.04,1.7,met)
save(dogname,dog)
guidename='SM_K01_Vent936Guides'; guides=surface(guidename)
for x in (-103.1,-68.1):
    z=zskin(x,-250)-2.2
    outer=capsule((-242,z),(-236.48,z),2.20,2.20)
    bore=capsule((-242,z),(-236.48,z),1.33,1.33)
    pierced(guides,[outer,bore],0,x-.44,x+.44,sg,met)
    y=-239.24
    lower=z+1.95;upper=zskin(x,y)-.81
    slab(guides,(x,y,(upper+lower)/2),(1.09,5.35,upper-lower),sg,.35)
    slab(guides,(x,y,upper-.27),(3.55,7.55,.71),sg,.65)
save(guidename,guides)
camname='SM_K01_Vent936Cam';cam=surface(camname)
# Replace the round crank stem with a tapered cheek showing both pin axes.
keep(cam,slice(0,284))
pierced(cam,[capsule(drive[1:],(-243,zc),1.52,1.31),circle((-243,zc),.83)],0,-85.67,-84.33,sg,met)
tube(cam,(-87.5,-243,zc),(-82.5,-243,zc),.82,met)
for x,side in [(-87.48,-1),(-82.52,1)]:
    tube(cam,(x,-243,zc),(x+side*.30,-243,zc),1.16,met,20)
save(camname,cam)
# Output rocker runs between the cheeks of the fork; a concentric bearing carrier stays on the wall.
rockname='SM_K01_Vent936Rotor';rock=surface(rockname)
# Detect the old planar casting by both extrusion planes and its authored profile only.
q=np.array(rock.faces)[:,:,:3]
oldweb=(np.isclose(q[:,:,0],-116.1,atol=.001)|np.isclose(q[:,:,0],-113.9,atol=.001)).all(1)
assert 30<=oldweb.sum()<=50,oldweb.sum()
keep(rock,~oldweb)
pierced(rock,[capsule(B[1:],O[1:],2.12,3.15),circle(B[1:],1.10),circle(O[1:],1.62)],0,-116.05,-113.95,sg,met)
for sign in (-1,1):
    ring(rock,O+sign*axis*3.26,sign*axis,3.23,1.64,.50,met)
# A keyed clamping hub on the side facing the operator reveals actual shaft rotation.
tube(rock,O+axis*3.30,O+axis*4.14,2.15,gr,6)
# The top of the sleeve faces the standing operator. A short radial lug belongs to the
# keyed hub; its narrow tip sweeps past the two fixed marks on the wall bearing.
up=unit(np.cross(axis,[0,-1.,0]))*-1
across=np.array([0.,1.,0.])
def shaft_point(x,r,angle):
    phi=np.deg2rad(angle)
    return O+(x-O[0])/axis[0]*axis+r*(cos(phi)*up+sin(phi)*across)
def sector(m,x1,x2,inner,outer,a,b,s):
    arc=np.linspace(a,b,max(3,int(abs(b-a)/3)+1))
    loops=[np.array([shaft_point(x,r,t) for t in arc]) for x,r in [(x1,inner),(x1,outer),(x2,outer),(x2,inner)]]
    mid=shaft_point((x1+x2)/2,(inner+outer)/2,(a+b)/2)
    for i,la in enumerate(loops):
        lb=loops[(i+1)%4]
        for j in range(len(arc)-1):
            face=np.array([la[j],la[j+1],lb[j+1],lb[j]])
            n=(axis if i==2 else -axis) if i in (0,2) else unit(face.mean(0)-shaft_point((x1+x2)/2,0,0))*(1 if i==1 else -1)
            g.face(m,face,n,s)
    for j in (0,-1):
        pts=[loop[j] for loop in loops];g.face(m,pts,np.mean(pts,axis=0)-mid,s)
sector(rock,-119.35,-117.0,3.16,6.48,-98,-87,met)
sector(rock,-119.38,-116.98,5.25,6.55,-95.7,-89.4,key)
save(rockname,rock)
rodname='SM_K01_Vent936Rod';rod=surface(rodname)
keep(rod,slice(0,96))
D=unit(B-P)
tube(rod,B-D*7.6,B-D*5.65,2.20,sg,8)
# Split the forged tip at the back of the pin. Each side has its own bored eye, supported from the nut.
for sign in (-1,1):
    end=B+np.array([sign*1.98,0,0])
    root=B-6.75*D
    heel=end+np.array([0,-4.95,.26])
    tube(rod,root+np.array([sign*.63,0,0]),heel,.94,sg,16,1.18)
    pierced(rod,[capsule(heel[1:],end[1:],1.28,2.05),circle(end[1:],1.10)],0,end[0]-.51,end[0]+.51,met,sg)
tube(rod,B-[2.78,0,0],B+[2.78,0,0],1.02,met)
for sign in (-1,1):
    q=B+np.array([sign*2.72,0,0])
    tube(rod,q,q+np.array([sign*.43,0,0]),1.48,gr,12)
save(rodname,rod)
# Machine a scalloped grip with a real open space. Keep the original casing, contact blades and latch ear.
cartname='SM_K01_Vent937Cartridge';cart=surface(cartname)
X,Y,Z=json.loads((dirs[2]/'mounts.json').read_bytes())['Cartridge']
q=np.array(cart.faces)[:,:,:3]-[X,Y,Z]
oldgrip=(abs(q[:,:,0]).max(1)<4.86)&(abs(q[:,:,1]).max(1)<.91)&(q[:,:,2].min(1)>6.50)
assert oldgrip.sum()==480,oldgrip.sum()
keep(cart,~oldgrip)
# Taper arches to flanged feet with an open central span instead of a pad on the case.
outer=[(-6.24,6.85),(-6.24,7.53),(-5.84,7.86),(-5.13,10.07),(-4.71,10.60),(-4.05,10.86),(4.05,10.86),(4.71,10.60),(5.13,10.07),(5.84,7.86),(6.24,7.53),(6.24,6.85),(4.72,6.85),(4.42,7.48),(3.93,9.52),(3.59,9.75),(-3.59,9.75),(-3.93,9.52),(-4.42,7.48),(-4.72,6.85)]
profile=np.array(outer)+[X,Z]
# Ear-clip the concave U profile; a convex hull triangulation can span the finger opening.
edges=[np.insert(profile,1,y,axis=1) for y in (Y-1.25,Y+1.25)]
for side,normal in zip(edges,([0,-1,0],[0,1,0])):
    for tri in tessellate_polygon([[Vector(v) for v in side]]):
        g.face(cart,[side[i] for i in tri],normal,met)
for i in range(len(profile)):
    j=(i+1)%len(profile);dx,dz=profile[j]-profile[i]
    g.face(cart,[edges[0][i],edges[0][j],edges[1][j],edges[1][i]],[-dz,0,dx],sg)
slab(cart,(X,Y,Z+10.74),(8.6,3.0,1.10),dk,.51)
for dx in (-5.66,5.66):slab(cart,(X+dx,Y,Z+7.13),(1.96,3.8,.58),sg,.55)
save(cartname,cart)
trayname='SM_K01_Vent936Tray';tray=surface(trayname)
# Inner fixed bearing housing has mounting feet and a separate bronze-coloured outer race.
cx=O+(-122.55-O[0])*np.array([1.,0.,-.063])
ring(tray,cx,axis,4.32,1.97,1.00,met)
sector(tray,-123.28,-120.13,4.17,6.66,-104,-68,gr)
for stop in (-92.5,-78.0):
    sector(tray,-123.30,-120.08,6.62,6.84,stop-1.25,stop+1.25,iv)
for yy in (-1,1):
    q=cx+np.array([.05,yy*5.55,-2.35])
    slab(tray,q,(1.72,3.15,5.28),sg,.66,0)
    tube(tray,q+[.79,0,0],q+[1.16,0,0],.95,met,6)
# Open mouths next to the removable unit lead into the fixed socket. The shorter corner is the polarization key.
for sign in (-1,1):
    cx=X+sign*8.40
    pts=np.array([[-6.3,.94],[6.2,.94],[6.2,3.95],[5.42,4.82],[-4.87,4.82],[-6.3,3.35]])+[Y,Z]
    pierced(tray,[pts],0,cx-.36,cx+.36,met,sg)
    for dy in (-4.62,4.62):
        slab(tray,(cx+sign*.39,Y+dy,Z+1.58),(1.27,2.1,2.75),gr,.37)
for dx in (-2.9,2.9):
    centre=np.array([X+dx,Y-.4])
    outer=g.outline(centre[0]-1.97,centre[0]+1.97,centre[1]-2.84,centre[1]+2.84,.48)
    inner=g.outline(centre[0]-1.36,centre[0]+1.36,centre[1]-2.1,centre[1]+2.1,.22)
    pierced(tray,[outer,inner],2,Z+1.98,Z+2.64,sg,met)
save(trayname,tray)
(out/'manifest.json').write_text(json.dumps({'parts':parts},indent=2))
print({k:r['triangles'] for k,r in parts.items()})

