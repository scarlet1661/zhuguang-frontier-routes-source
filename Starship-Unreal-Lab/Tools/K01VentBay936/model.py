"""K-01 inspection bay. Dimensions are centimetres in ship-local space."""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))
from scan import *
from math import sin,cos,pi
from itertools import pairwise
from mathutils.geometry import tessellate_polygon
from mathutils import Vector
from collections import OrderedDict
io=g.io
out.mkdir(parents=True,exist_ok=True)
io.HERE=out
rows={}; parts={}
prior=json.loads((prev/'manifest.json').read_bytes())['parts']
route=json.loads((prev/'route.json').read_bytes())
hinge=np.array(route['hinge']); latch=np.array(route['latch'])
slope=(hinge[2]-1.3-(latch[2]-2.4))/63.
def skin(x,y):
    return hinge[2]-1.3+(x+85)*(-.0145556)+(y+180)*slope
def floor(x,y):return skin(x,y)-17.2
fixed=io.Surface(); moving=io.Surface(); cylinder=io.Surface(); rod=io.Surface(); dog=io.Surface(); lid=io.Surface()
def reg(name,m,mats,piv,path,old=None):
    io.ORIGINS[name]=np.array(piv,dtype=float);io.ASSET=path
    rows[name]=io.register(name,m,mats,uv,old,{'sourcePivotCm':list(piv)})
def export(name,m,piv):
    inds=sorted(set(m.slots));m.slots=[inds.index(i) for i in m.slots]
    mats={list(g.MATERIALS)[i]:list(g.MATERIALS.values())[i] for i in inds}
    reg('SM_K01_Vent936'+name,m,mats,piv,'/Game/K01Vent936')
def slab(m,c,size,s,r=1,bevel=.32,axis=2):g.slab(m,c,size,s,r,bevel,axis)
def tube(m,a,b,r,s,n=18,r2=None):g.tube(m,a,b,r,s,n,r2)
iv,dk,gr,met,sg,key=range(6)
def screw(m,x,y,z,r=.75):
    tube(m,(x,y,z-.18),(x,y,z+.18),r,met,12)
    slab(m,(x,y,z+.19),(1.18*r,.18,.10),gr,.06,.02)
def skin_plate(m,poly,axis,lo,hi,s):
    a=g.ring(np.asarray(poly),lo,axis);b=g.ring(np.asarray(poly),hi,axis)
    mid=(a.mean(0)+b.mean(0))*.5
    for i in range(len(a)):
        j=(i+1)%len(a);pts=[a[i],a[j],b[j],b[i]]
        n=np.cross(a[j]-a[i],b[i]-a[i]);g.face(m,pts,n,s)
    for arr,normal in ((a,-np.eye(3)[axis]),(b,np.eye(3)[axis])):
        for inds in tessellate_polygon([[Vector(v) for v in arr]]):
            g.face(m,[arr[i] for i in inds],normal,s)
def xyloop(m,a,b,s):
    for i in range(len(a)):
        j=(i+1)%len(a);g.face(m,[a[i],a[j],b[j],b[i]],[0,0,1],s)
def sweep(m,points,r,s):
    # Rings share an averaged tangent to give the loom uninterrupted elbows.
    pts=np.array(points,float); rings=[]
    for i,p in enumerate(pts):
        tangent=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]
        tangent/=np.linalg.norm(tangent);e=np.cross(tangent,[0,0,1.]);e/=np.linalg.norm(e);f=np.cross(tangent,e)
        rings.append(np.array([p+r*(cos(t)*e+sin(t)*f) for t in np.arange(12)*2*pi/12]))
    for a,b in pairwise(rings):g.band(m,a,b,s)
def rounded_wire(points,r):
    pts=np.array(points,float);line=[pts[0]]
    for i in range(1,len(pts)-1):
        a,b,c=pts[i-1:i+2];u=b-a;v=c-b
        l=min(2.4,np.linalg.norm(u)*.36,np.linalg.norm(v)*.36)
        A=b-u/np.linalg.norm(u)*l;C=b+v/np.linalg.norm(v)*l
        for t in np.linspace(0,1,7):line.append((1-t)**2*A+2*t*(1-t)*b+t*t*C)
    line.append(pts[-1]);sweep(fixed,line,r,dk)
# Remove exactly the old dummy pipes and pedestals. The coaming, hinge barrels
# and all route support geometry retain their old corners and original materials.
rr=prior['SM_K01_Roof935Station'];stat=io.read_surface(io.source.batch_models(prev/rr['fbx'],{rr['part']})[rr['part']],100,np.zeros(3))
v=np.array(stat.faces)[:,:,:3]
old=(v[:,:,0].min(1)>=-131)&(v[:,:,0].max(1)<-39)&(v[:,:,1].min(1)>-235)&(v[:,:,1].max(1)<-194)&(v[:,:,2].min(1)>290)
assert old.sum()==896
stat.faces=list(np.array(stat.faces)[~old]);stat.slots=list(np.array(stat.slots)[~old])
reg(rr['part'],stat,rr['slotAssets'],rr['pivotCm'],'/Game/K01Roof935',rr['sha256'])
# Move the original louvre surface, including imported normals and UVs, off the fixed skin.
assert cut.sum()==28
orig=np.asarray(hull.faces);slots=np.asarray(hull.slots)
blade=io.Surface();leaf=orig[cut].copy()
# Running clearance beneath the two stationary grille ties and between end cheeks.
leaf[:,:,0]=-278+(leaf[:,:,0]+278)*234.4/238.
leaf[:,:,2]-=2.6
blade.faces=list(leaf);bs=slots[cut]
used=sorted(set(bs));blade.slots=[used.index(i) for i in bs]
hull.faces=list(orig[~cut]);hull.slots=list(slots[~cut])
reg('part_02484',hull,hrow['slotAssets'],hrow['pivotCm'],hrow['asset'].split('/Meshes')[0],hrow['sha256'])
P=np.array([-97.,-244.,310.7]);O=np.array([-115.,-219.,317.]);B=O+[0,1.6,-9.1]
axis=np.array([1.,0.,-.063]);axis/=np.linalg.norm(axis)
def shaft(x):return O+(x-O[0])*np.array([1.,0.,-.063])
reg('SM_K01_Vent936Blade',blade,{list(hrow['slotAssets'])[i]:list(hrow['slotAssets'].values())[i] for i in used},O,'/Game/K01Vent936')
# One deep-drawn floor with a forked stiffening bead. Rings blend continuously into the sheet.
rect=[(-85,-241),(-85,-215),(-67,-195),(-85,-215),(-104,-196)]
segments=[(rect[i],rect[i+1]) for i in (0,1,3)]
def height(x,y):
    d=1000.
    for (a,b),(c,e) in segments:
        u,v=c-a,e-b;t=np.clip(((x-a)*u+(y-b)*v)/(u*u+v*v),0,1)
        d=min(d,((x-a-u*t)**2+(y-b-v*t)**2)**.5)
    return floor(x,y)+1.8*(1+cos(pi*min(d/3.3,1)))/2
def ends(y):
    cham=max(0,6-min(y+251,-183-y))
    return -125+cham,-45-cham
grid=[]
for y in np.linspace(-251,-183,50):
    a,b=ends(y);line=[]
    for x in np.linspace(a,b,54):
        n=np.array([-(height(x+.04,y)-height(x-.04,y))/.08,-(height(x,y+.04)-height(x,y-.04))/.08,1])
        n/=np.linalg.norm(n);line.append([x,y,height(x,y),*n,x/80,y/80,x/80,y/80])
    grid.append(line)
for a,b in pairwise(grid):
    for i in range(len(a)-1):fixed.add(np.array([a[i],a[i+1],b[i+1],b[i]]),sg)
outline=np.array([[-125,-245],[-119,-251],[-51,-251],[-45,-245],[-45,-189],[-51,-183],[-119,-183],[-125,-189]],float)
def lip(scale,z):
    a=np.array([-85,-217])+(outline+np.array([85,217]))*scale
    return np.array([[x,y,floor(x,y)+z] for x,y in a])
for a,b,s in [(lip(1.027,2.6),lip(1.005,2.8),sg),(lip(1.005,2.8),lip(.987,.15),sg)]:xyloop(fixed,a,b,s)
for x,y in [(-119,-243),(-51,-243),(-50,-192),(-119,-191)]:screw(fixed,x,y,height(x,y)+.15)
# Two cable glands on one mounting flange feed a clipped harness; a removable controller is on the left.
x,y=-66,-233;z=floor(x,y)
slab(fixed,(x,y,z+1.9),(22,19,3.7),gr,1.6);slab(fixed,(x,y,z+4.0),(21.8,18.6,1.2),sg,1.5)
for dx in (-8.9,8.9):
    for dy in (-7.2,7.2):screw(fixed,x+dx,y+dy,z+4.65,.64)
screw(fixed,x-3,y-1,z+4.72,1.65)
wire_start=len(fixed.faces)
slab(fixed,(-63,-190,302.5),(19,5.8,7.3),sg,1.1)
for x in (-68,-58):
    for y1,y2,rad,mat,n in [(-192.9,-194.5,2.45,met,6),(-194.5,-197.1,1.95,gr,18),(-197.1,-198.2,1.8,met,20)]:
        tube(fixed,(x,y1,302.6),(x,y2,302.6),rad,mat,n)
    dest=-49 if x==-58 else -53
    rounded_wire([(x,-198,302.6),(x,-204,301),(dest,-207,300.7),(dest,-236,300.2),(-57,-237 if x==-58 else -231,300.2)],.8)
for y in (-212,-224):
    slab(fixed,(-51,y,300.8),(7.5,1.45,1.75),met,.4)
rounded_wire([(-48,-214,300.6),(-48,-194,302),(-52,-186,302.8),(-105,-186,302.8),(-113,-190,303)],.9)
for x in (-60,-83,-98):slab(fixed,(x,-186,303.1),(1.4,3,1.7),met,.4)
slab(fixed,(-115,-193,301),(11,9,5.8),gr,1.3)
slab(fixed,(-115,-193,304.1),(11.2,8.8,1),sg,1.1)
for x in (-118.6,-111.4):screw(fixed,x,-193,304.7,.65)
for f in fixed.faces[wire_start:]:f[:,2]+=8.2
# Body trunnion, feet, gland, polished piston and a clevis pivot. Housing and rod
# orient to the same pin centres at every frame; metal enters the nose gland.
def normal(d):return d/np.linalg.norm(d)
D=normal(B-P);side=normal(np.cross(D,[0,0,1]))
def body_at(t):return P+D*t
slab(fixed,(-97,-243,305.5),(16,13,3.4),gr,1.4)
for k in (-1,1):
    c=P+side*k*4.15
    tube(fixed,c-side*.9,c+side*.9,3.55,sg)
    slab(fixed,(c[0],c[1],308.1),(3,4.8,5.2),gr,.6)
for x in (-103,-91):screw(fixed,x,-247,307.35,.9)
tube(cylinder,P-side*5.5,P+side*5.5,1.55,met)
for a,b,r,rad,mat in [(0,1,3.6,4.3,gr),(1,4,4.3,4.3,gr),(4,5,4.3,5.3,sg),(5,14.4,5.3,5.3,gr),(14.4,15.2,5.3,4.8,met),(15.2,17.1,4.8,4.8,gr),(17.1,18.0,4.1,3.5,met),(18.,18.5,3.5,2.4,dk)]:
    tube(cylinder,body_at(a),body_at(b),r,mat,30,rad)
tube(rod,B-D*16,B-D*3.0,1.45,met,24)
tube(rod,B-D*4.6,B-D*2.3,2.45,sg,8)
for k in (-1,1):
    off=k*np.array([1.85,0,0])
    tube(rod,B-D*3.7+off,B+off,1.22,sg)
    tube(rod,B+off-[.7,0,0],B+off+[.7,0,0],2.05,sg)
tube(rod,B-[3.0,0,0],B+[3.0,0,0],1.06,met)
# Continuous torque spindle exits the pocket through a bolted bearing and reaches
# the actual blade. End webs support the blade from underneath, beneath its guards.
tube(moving,shaft(-396),shaft(-111.5),1.6,met,24)
def bearing(x,rad):
    c=shaft(x)
    tube(fixed,c-axis*.8,c+axis*.8,rad,gr,30)
    tube(fixed,c+axis*.8,c+axis*1.7,rad*.72,sg)
    for angle in (45,135,225,315):
        t=np.deg2rad(angle);q=c+[0,cos(t)*(rad-.85),sin(t)*(rad-.85)]
        tube(fixed,q+axis*.82,q+axis*1.22,.53,met,8)
bearing(-125,4.55);bearing(-391,3.3)
# Fasten the casting to the fixed well wall.
slab(fixed,(-125.4,-219,314.0),(3.9,15.0,13.9),gr,1.4,axis=0)
for x in (-163,-390):
    q=shaft(x)
    for y in (-215.1,-203.3):
        z=329.1+(-159-x)*.063
        tube(moving,q,(x,y,z),1.5,gr,12)
tube(moving,O-axis*5,O+axis*2.1,3.55,sg)
tube(moving,O+axis*2.0,O+axis*2.6,2.0,met,12)
# Profiled rocker removes the toy-cylinder appearance and wraps both pin bosses.
poly=[(y,z+5.3) for y,z in [(-222.6,312.5),(-222.4,315),(-220.1,316),(-216.7,315.3),(-215.7,312.3),(-215.5,304.6),(-215.4,302.5),(-216.2,300.5),(-218.8,300.4),(-219.7,302),(-219.9,306.7)]]
skin_plate(moving,poly,0,-116.1,-113.9,sg)
# On closing, the sliding noses engage under the two crosspins. The top pull
# rotates a short cam into the yoke's oblong slot before the cover lifts.
for x in (-109.,-62.):
    z=skin(x,-250)-5.0; yy=-250.7
    for s in (-1,1):
        slab(fixed,(x+s*3.6,-251.8,z-.2),(1.3,4.5,5.5),gr,.45)
    tube(fixed,(x-4.45,yy,z),(x+4.45,yy,z),1.05,met)
    # Thin elbow with an undercut; 0.35 cm vertical running clearance below pin.
    outline=[(-246.2,z+3.6),(-243.7,z+3.6),(-243.7,z-2.2),(-245,z-3.7),(-252.1,z-3.7),(-252.5,z-2.25),(-251.7,z-1.4),(-247,z-1.4),(-246.2,z-.7)]
    skin_plate(dog,outline,0,x-2.15,x+2.15,met)
    for s in (-1,1):
        slab(lid,(x+s*3.05,-241.5,z+3.65),(1.3,12.5,2.35),gr,.35)
    slab(dog,(x,-243.2,z+3.0),(4.25,6.0,1.55),sg,.5)
    for y in (-238,-244.8):screw(lid,x+3.1,y,z+4.85,.48)
a=np.array([-109,-242,skin(-109,-250)-2.2]);b=np.array([-62,-242,skin(-62,-250)-2.2])
tube(dog,a,b,1.05,sg)
# Shaft crosses the lid to the underside cam; its offset pin engages the sliding crosshead.
cam=io.Surface();pinion=io.Surface()
# Two equal compact gear sectors reverse the handle motion below its faceplate.
gearaxis=np.array(route['axis']);drive=latch-np.array([0,0,3.5])
def gearwheel(mesh,p,phase):
    tube(mesh,p-gearaxis*1.08,p+gearaxis*1.08,1.54,met,24)
    ring=[]
    for i in range(12):
        for s,r in ((-.49,1.52),(-.26,1.92),(.10,1.92),(.36,1.52)):
            t=2*pi*(i+s+phase)/12;ring.append((p[1]+r*cos(t),p[2]+r*sin(t)))
    skin_plate(mesh,ring,0,p[0]-1.0,p[0]+1.0,gr)
gearwheel(pinion,latch,0);gearwheel(cam,drive,.5)
camend=drive+[0,0,-7.2]
tube(cam,drive,camend,1.18,gr)
tube(cam,camend-gearaxis*2.2,camend+gearaxis*2.2,.82,met)
for y in (-244.5,-241.5):
    slab(dog,(-85,y,drive[2]-4.4),(6.8,1.1,8.0),gr,.4)
for name,m,piv in [('Tray',fixed,[0,0,0]),('Rotor',moving,O),('Motor',cylinder,P),('Rod',rod,B),('Dogs',dog,latch),('Guides',lid,hinge),('Pinion',pinion,latch),('Cam',cam,drive)]:
    export(name,m,piv)
spec={'hinge':hinge.tolist(),'axis':route['axis'],'latch':latch.tolist(),'shaftAxis':axis.tolist(),'shaft':O.tolist(),'rodPin':B.tolist(),'motorPin':P.tolist(),'pivots':{k.removeprefix('SM_K01_Vent936'):v['pivotCm'] for k,v in rows.items() if k.startswith('SM_K01_Vent936')}}
(out/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
(out/'rig.json').write_text(json.dumps(spec,indent=2))
print('ASSETS',[(k,v['triangles']) for k,v in rows.items()],flush=True)
