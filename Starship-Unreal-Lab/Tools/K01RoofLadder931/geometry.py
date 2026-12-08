from pathlib import Path
import math,json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ServiceLadder930 import geometry as g
from Exterior748.model import clip
from K01Transom920.model.inspect import base
from mathutils.bvhtree import BVHTree
from K01RoofLadder931.section import OUT
MODEL=OUT/'model';MODEL.mkdir(parents=True,exist_ok=True)
io=g.io;io.HERE=MODEL;rows={};pins=[]
def emit(name,m,pivot=(0,0,0),slots=None,asset='/Game/K01Roof931',basehash=None):
    key=name;io.ASSET=asset;io.ORIGINS[key]=np.array(pivot,dtype=float)
    if slots is None:
        used=sorted(set(m.slots));m.slots=[used.index(x) for x in m.slots]
        slots={list(g.MATERIALS)[i]:list(g.MATERIALS.values())[i] for i in used}
    rows[key]=io.register(key,m,slots,['UVMap','UV1'],basehash,{'sourcePivotCm':list(pivot)})
def mesh(name,fn):
    m=io.Surface();fn(m);emit('SM_K01_Roof'+name,m)
body,row,uv=base(OUT.parent/'K01Port18Study/client-model-r1')
orig=np.array(body.faces);p=orig[:,:,:3];slots=np.array(body.slots)
tree=BVHTree.FromPolygons(p.reshape(-1,3).tolist(),np.arange(len(p)*3).reshape(-1,3).tolist(),all_triangles=True)
def skin(x,z):
    pt,_,_,_=tree.ray_cast((x,-800,z),(0,1,0),1200)
    if pt is None:raise ValueError((x,z))
    return pt.y
def roof(x,y):
    pt,_,_,_=tree.ray_cast((x,y,700),(0,0,-1),800)
    if pt is None:raise ValueError((x,y))
    return pt.z
x0,x1,z0,z1=174.,298.,-57.,-20.
outer=g.outline(x0,x1,z0,z1,3);inner=g.outline(x0+.4,x1-.4,z0+.38,z1-.38,2.8)
cut=io.Surface();lid=io.Surface();keep=np.ones(len(p),bool)
sel=(p[:,:,0].min(1)<x1)&(p[:,:,0].max(1)>x0)&(p[:,:,2].min(1)<z1)&(p[:,:,2].max(1)>z0)&(p[:,:,1].min(1)<-306)&(p[:,:,1].max(1)>-354)
for i in np.flatnonzero(sel):
    inside,rim=clip(orig[i],outer,True)
    if inside is None or len(inside)<3:continue
    if np.mean(inside[:,1])>skin(*inside[:,[0,2]].mean(0))+2.:continue
    keep[i]=False
    for strip in rim:cut.add(strip,slots[i])
    kept,_=clip(inside,inner)
    if kept is not None and len(kept)>2:lid.add(kept,slots[i])
assert 0<(~keep).sum()<130 and len(lid.faces)>2
body.faces=list(orig[keep])+cut.faces;body.slots=list(slots[keep])+cut.slots
emit('part_02484',body,row['pivotCm'],row['slotAssets'],row['asset'].split('/Meshes')[0],row['sha256'])
hinge=[236,skin(236,z0),z0]
def skin_ring(o,depth):
    return np.array([[x,skin(x,z)+depth*.864,z+depth*.503] for x,z in o])
fl=skin_ring(inner,.0);back=skin_ring(inner,1.65)
lip=next(i for i,s in enumerate(list(row['slotAssets'])) if s=='mat_0237')
g.band(lid,fl,back,lip)
for i in range(len(back)):g.face(lid,[back.mean(0),back[i],back[(i+1)%len(back)]],[0,.86,.5],lip)
used=sorted(set(lid.slots))
lid.slots=[used.index(x) for x in lid.slots]
shell_materials=list(row['slotAssets'].items())
emit('SM_K01_RoofLid',lid,hinge,dict(shell_materials[i] for i in used))
angle=math.radians(30);cs,sn=math.cos(angle),math.sin(angle)
q=np.array([[1,0,0],[0,cs,-sn],[0,sn,cs]])
def loc(x,y,z):return np.array(hinge)+q@np.array([x,y,z])
def transform(m):
    for face in m.faces:
        face[:,:3]=face[:,:3]@q.T+hinge;face[:,3:6]=face[:,3:6]@q.T
def cabinet(m):
    g.slab(m,(0,27.,21),(119,2.4,43),g.DARK,3)
    for u in [-39,0,39]:
        for side in [-1,1]:g.slab(m,(u+side*16,13.5,5.2),(2.2,24,2),g.METAL)
    for x in [-61,61]:g.slab(m,(x,13.5,21),(2,26,42),g.FRAME)
    for z in [0,42]:g.slab(m,(0,13.5,z),(120,26,1.6),g.FRAME)
    transform(m)
    g.band(m,skin_ring(outer,.55),skin_ring(outer,4.5),g.FRAME,True)
mesh('Pocket',cabinet)
def liner(m):
    for x in [-40,0,40]:g.slab(m,(x,2.6,20),(1.4,1.5,30),g.FRAME)
    for x in [-36,36]:g.tube(m,(x-5,1.4,1.2),(x+5,1.4,1.2),1.2,g.METAL)
    transform(m)
    for face in m.faces:face[:,:3]-=hinge
mesh('LidBack',liner)
for j in range(4):
    def flight(m):
        w=59-5*j
        for side in [-1,1]:
            x=side*w/2;g.slab(m,(x,0,-50),(2.8,2.6,100),g.SAGE,1.1,.5)
            if j==3:g.slab(m,(x,0,-99.),(4.5,4.8,4.2),g.FRAME,1)
        for h in [12,40,68,96]:
            # At extension the lowest rung of each outer flight overlaps the first of the next.
            if j<3 and h==96:continue
            g.slab(m,(0,0,-h),(w+1,3.5,3.1),g.FRAME,1.15,.45)
    mesh('Flight'+str(j),flight)
def brackets(m):
    for x in (336,394):
        for z in (107,196):
            y=skin(x,z);g.slab(m,(x,y-2,z),(7,6,9),g.SAGE,1.4)
    for j,z in enumerate((220,247,274,300)):
        y=min(skin(336,z),skin(394,z))-1.
        pins.append([365.,y,z])
        for x in (339,391):
            y0=skin(x,z);g.tube(m,(x,y0+1,z),(x,y,z),2.15,g.SAGE)
            g.tube(m,(x-3.6,y,z),(x+3.6,y,z),2.25,g.SAGE)
    for x in (329,401):
        for y in (-309,-266):
            z=roof(x,y);g.tube(m,(x,y,z-.8),(x,y,z+2.1),2.7,g.SAGE)
    for y in (-318,-309,-300,-291):
        g.tube(m,(344,y,roof(344,y)+.35),(386,y,roof(386,y)+.35),.65,g.FRAME)
mesh('Mounts',brackets)
def step(m):
    for x in [-26,26]:g.tube(m,(x,0,0),(x,0,-19.),1.6,g.SAGE)
    g.slab(m,(0,0,-19.),(55,3.4,2.9),g.FRAME,1,.35)
mesh('Step',step)
def handle(m):
    # Each side is a lifting hoop with a recessed socket at both ends.
    for y,z in [(0,0),(43,6.9)]:g.tube(m,(0,y,z-66),(0,y,z+3.2),1.85,g.METAL)
    poly=[(0,3.2),(2,6.7),(5.7,8.6),(36,14),(40.5,13),(43,10.1)]
    for (y,z),(u,v) in zip(poly,poly[1:]):g.tube(m,(0,y,z),(0,u,v),1.95,g.SAGE)
mesh('Handrail',handle)
deckZ=roof(365,-265)
(OUT/'layout.json').write_text(json.dumps(dict(hinge=hinge,pins=pins,handrails=[[x,-309,roof(x,-309)] for x in [329,401]],roofZ=deckZ,drawer=loc(-39,11.5,21).tolist(),spare=loc(0,11.5,21).tolist(),pump=loc(39,13.,21).tolist(),roofSamples=[[y,roof(365,y)] for y in (-328,-316,-305,-290,-265,-235,-210)],cutFaces=int((~keep).sum())),indent=2))
(MODEL/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
print('931',len(rows),(OUT/'layout.json').read_text(),flush=True)

