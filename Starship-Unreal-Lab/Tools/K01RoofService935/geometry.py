"""Make the recessed exchanger service hatch, skin-following tread and shouldered landing."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey import *
from Exterior748.model import clip
model.mkdir(parents=True,exist_ok=True)
io=g.io;io.HERE=model
fixed=io.Surface();door=io.Surface();pull=io.Surface()
rows={}
def reg(name,m,mats,pivot,old=None):
 io.ORIGINS[name]=np.array(pivot,float)
 rows[name]=io.register(name,m,mats,uv,old,{'sourcePivotCm':list(pivot)})
from restore import single_socket
restored=single_socket(base,ev,g);raw=np.array(restored.faces);p=raw[:,:,:3]
hole=np.array([[-130,-249],[-123,-256],[-47,-256],[-40,-249],[-40,-184],[-46,-178],[-124,-178],[-130,-184]],float)
# Existing skin, secondary shell and trim must all be opened, down to the installed tray.
selected=(p[:,:,0].max(1)>-130)&(p[:,:,0].min(1)<-40)&(p[:,:,1].max(1)>-256)&(p[:,:,1].min(1)<-178)&(p[:,:,2].max(1)>288)
rebuilt=io.Surface();slots=np.array(restored.slots)
rebuilt.faces=list(raw[~selected]);rebuilt.slots=list(slots[~selected]);count=0
for tri,slot in zip(raw[selected],slots[selected]):
 t=tri.copy();t[:,[1,2]]=t[:,[2,1]]
 inside,rims=clip(t,hole,True)
 if inside is None or inside[:,1].mean()<288:
  rebuilt.add(tri,slot);continue
 count+=1
 for poly in rims:
  poly[:,[1,2]]=poly[:,[2,1]];rebuilt.add(poly,slot)
assert count>0
io.ASSET=row['asset'].split('/Meshes')[0]
reg('part_02484',rebuilt,row['slotAssets'],row['pivotCm'],row['sha256'])
# Remove the four blind-guide faces and bushings belonging to the retired handhold.
baydir=ev/'K01LadderRetract934/model';k='SM_K01_FlushBay'
r=json.loads((baydir/'manifest.json').read_bytes())['parts'][k]
bay=io.read_surface(io.source.batch_models(baydir/r['fbx'],{k})[k],100,np.array(r['pivotCm']))
xyz=np.array(bay.faces)[:,:,:3]
right=(xyz[:,:,0].min(1)>396.9)&(xyz[:,:,0].max(1)<405.1)&(xyz[:,:,1].min(1)>-313.1)&(xyz[:,:,1].max(1)<-261.9)&(xyz[:,:,2].min(1)>296)
assert sum(right)>150
bay.faces=list(np.array(bay.faces)[~right]);bay.slots=list(np.array(bay.slots)[~right])
io.ASSET=r['asset'].split('/Meshes')[0];reg(k,bay,r['slotAssets'],r['pivotCm'],r['sha256'])
# Local lid plane follows the deck. The recess contains the end of the vane spindle and its pinned link.
slope=(roof(-85,-178)-roof(-85,-256))/78;tilt=(roof(-40,-217)-roof(-130,-217))/90
def h(x,y):return roof(-85,-217)+slope*(y+217)+tilt*(x+85)
def loop(scale,lift):
 c=hole.mean(0);a=c+(hole-c)*scale
 return np.array([[x,y,h(x,y)+lift] for x,y in a])
def strip(m,a,b,slot):
 for j in range(len(a)):
  k=(j+1)%len(a);g.face(m,[a[j],a[k],b[k],b[j]],[0,0,1],slot)
def cap(m,a,n,s):
 for j in range(len(a)):g.face(m,[a.mean(0),a[j],a[(j+1)%len(a)]],n,s)
strip(fixed,loop(1.045,.55),loop(.948,.6),g.SAGE)
g.band(fixed,loop(.948,.6),loop(.944,-28),g.FRAME,True)
cap(fixed,loop(.944,-28),[0,0,1],g.DARK)
hinge=(-85.,-180.,h(-85,-180)+1.3);axis=np.array([1.,0.,tilt]);axis/=np.linalg.norm(axis)
def axle(x):return np.array(hinge)+(x+85)*np.array([1.,0.,tilt])
for a,b in [(-122,-115),(-91,-79),(-55,-48)]:g.tube(fixed,axle(a),axle(b),2.1,g.FRAME)
for a,b in [(-114,-93),(-77,-56)]:g.tube(door,axle(a),axle(b),1.9,g.METAL)
top=loop(.929,.85);lower=loop(.929,-1.4)
cap(door,top,[0,0,1],g.PAINT);g.band(door,lower,top,g.SAGE);cap(door,lower,[0,0,-1],g.SAGE)
for x in (-109,-62):
 g.slab(door,(x,-215,h(x,-215)-2),(3.3,48,2.5),g.SAGE,.55,axis=2)
# Face plate, swivel pin and raised pull, shaped to fit one hand.
latch=(-85.,-243.,h(-85,-243)+2.4)
g.slab(door,(-85,-242,latch[2]-.9),(22,12,1.5),g.FRAME,2,axis=2)
for x in (-92.,-78.):
 g.tube(pull,(x,-243,latch[2]),(x,-248,latch[2]+2.8),1.3,g.METAL,14)
g.tube(pull,(-93,-248,latch[2]+2.8),(-77,-248,latch[2]+2.8),1.75,g.SAGE,18)
for x in (-113.,-62.):
 z=h(x,-221)-18
 g.slab(fixed,(x,-220,z-5),(13,24,12),g.SAGE,1.8,axis=2)
 g.tube(fixed,(x,-230,z+1),(x,-199,z+1),3.7,g.FRAME)
g.tube(fixed,(-128,-217,307),(-57,-217,307),3.8,g.METAL)
g.tube(fixed,(-109,-217,307),(-99,-203,312),3.0,g.SAGE)
g.tube(fixed,(-99,-203,312),(-62,-202,307),1.9,g.METAL)
g.tube(fixed,(-126,-225,302),(-122,-199,302),3,g.FRAME)
# Cut-back deck edges follow the actual skin. Deep ends land in the beveled ship plating.
def step(poly,topfun,depth=18):
 a=np.array([[x,y,topfun(x,y)] for x,y in poly],float)
 b=a.copy()
 for v in b:
  r=roof(*v[:2])
  v[2]=max(v[2]-depth,min(v[2]-1.9,(r if r is not None and r>270 else v[2]-12)-.8))
 c=a.copy();mid=a[:,:2].mean(0);c[:,:2]=mid+.978*(a[:,:2]-mid);c[:,2]+=.45
 g.band(fixed,b,a,g.SAGE);strip(fixed,a,c,g.METAL);cap(fixed,c,[0,0,1],g.FRAME);cap(fixed,b,[0,0,-1],g.SAGE)
def grip(x,y,z,length):
 g.slab(fixed,(x,y,z),(2.3,length,.62),g.SAGE,.6,axis=2)
step([[320,-355],[350,-359],[360,-351],[358,-331],[333,-323],[318,-328]],lambda x,y:311,2.7)
step([[288,-348],[314,-350],[332,-339],[328,-313],[301,-304],[285,-310]],lambda x,y:319.1)
step([[221,-325],[235,-338],[284,-337],[305,-329],[308,-311],[296,-287],[281,-265],[233,-266],[220,-277]],lambda x,y:327.2)
for x,y,z,l in [(330,-339,311.55,17),(341,-342,311.55,16),(299,-327,319.65,18),(311,-328,319.65,22)]+[(x,-302,327.8,41) for x in range(237,286,9)]:
 grip(x,y,z,l)
# A single bent cheek ties the inner edges of all three levels directly into the ship plating.
points=[(354,-334,309.6),(337,-329,310.6),(325,-326,316.7),(306,-321,317.8),(293,-318,325.3),(275,-314,326.1)]
last=None
for x,y,z in points:
 bottom=max(roof(x,y)-.7,z-(2.6 if x>331 else 10.))
 section=np.array([[x,y-1.6,bottom],[x,y+1.6,bottom],[x,y+1.6,z],[x,y-1.6,z]])
 if last is not None:
  for j,n in enumerate(([0,0,-1],[0,1,0],[0,0,1],[0,-1,0])):
   k=(j+1)%4;g.face(fixed,[last[j],last[k],section[k],section[j]],n,g.SAGE)
 else:cap(fixed,section,[1,0,0],g.SAGE)
 last=section
cap(fixed,last,[-1,0,0],g.SAGE)
# Independent segmented nonslip surface follows the original camber; sides return directly into the roof.
# The upper side remains clear of the existing recessed latches.
xs=list(range(-132,221,8))+[224,228,232]
from functools import lru_cache
@lru_cache(None)
def shoulder(x,y):
 # Span the pressed cover's diagonal hem with a continuous shallow formed strip.
 if not 68<=x<=180:return roof(x,y)+.95
 top=max(roof(u,y+dy)+1.7-abs(x-u)*.17-abs(dy)*.05 for u in range(int(x)-44,int(x)+45,2) for dy in (-4,0,4))
 return max(roof(x,y)+.95,top)
def walkz(x,y):
 if x<=176:return shoulder(x,y)
 f=np.clip((x-176)/56,0,1);return (1-f)*shoulder(x,y)+f*327.2
ys=[-311,-300,-289,-277,-265]
for a,b in zip(xs,xs[1:]):
 for j,(c,d) in enumerate(zip(ys,ys[1:])):
  corners=[(a,c),(b,c),(b,d),(a,d)]
  pts=np.array([[x,y,walkz(x,y)] for x,y in corners])
  g.face(fixed,pts,[0,0,1],g.SAGE)
  for i in ([0] if j==0 else [2] if j==len(ys)-2 else []):
   s=pts[[i,(i+1)%4]];v=s.copy()
   for q in v:q[2]=min(q[2]-1,roof(*q[:2])-.4)
   g.face(fixed,[s[0],s[1],v[1],v[0]],[0,-1 if i==0 else 1,0],g.FRAME)
for x in range(-123,223,9):
 for c,d in zip([-306,-300,-289,-277],[-300,-289,-277,-271]):
  pts=np.array([[u,y,walkz(u,y)+.42] for u,y in [(x,c),(x+2,c),(x+2,d),(x,d)]])
  g.face(fixed,pts,[0,0,1],g.FRAME)
# One outer handhold at the ladder-to-step transfer, both foot flanges rooted in the shell.
for x,y in [(230,-339),(202,-339)]:
 z=roof(x,y)
 g.slab(fixed,(x,y,z+.55),(7.5,6,2.6),g.SAGE,1,axis=2)
 g.tube(fixed,(x,y,z),(x,y,360.5),1.8,g.METAL)
g.tube(fixed,(202,-339,360),(206,-339,365),1.8,g.SAGE)
g.tube(fixed,(206,-339,365),(226,-339,365),1.8,g.SAGE)
g.tube(fixed,(226,-339,365),(230,-339,360),1.8,g.SAGE)
io.ASSET='/Game/K01Roof935'
for name,m,piv in [('Station',fixed,(0,0,0)),('Cover',door,hinge),('Latch',pull,latch)]:
 used=sorted(set(m.slots));m.slots=[used.index(i) for i in m.slots];mats={list(g.MATERIALS)[i]:list(g.MATERIALS.values())[i] for i in used}
 reg('SM_K01_Roof935'+name,m,mats,piv)
route=[(365,-474,-161.5),(365,-461,6),(365,-428,192),(365,-411,270),(365,-385,300),(357,-364,311.9),(347,-357,314.1),(337,-351,318.3),(332,-350,319.2),(325,-348,322.0),(305,-345,324.9),(302,-342,327.6),(298,-336,330.1),(287,-320,329.9),(260,-295,329.9)]
walk=[route[-1]]+[(x,-289,walkz(x,-289)+2.6) for x in list(range(228,-82,-8))+[-85]]
(model/'route.json').write_text(json.dumps(dict(hinge=hinge,axis=axis.tolist(),latch=latch,ascent=route,walk=walk,aperture=hole.tolist(),removedTriangles=count),indent=2))
(model/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
