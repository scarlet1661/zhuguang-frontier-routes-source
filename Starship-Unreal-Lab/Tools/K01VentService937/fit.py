"""Triangle sweeps for the added removable part, lid gear and fixed shaft fittings."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Matrix,Vector
from math import radians,sin
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
ev=here.parents[1]/'Automation/Evidence'; out=ev/here.name
def read(p):return json.loads(p.read_bytes())
dirs=[ev/k/'model' for k in ('K01RoofService935','K01VentBay936',here.name)]
rows={k:(d,r) for d in dirs for k,r in read(d/'manifest.json')['parts'].items()}
def mesh(name):
    d,r=rows[name];m=io.read_surface(io.source.batch_models(d/r['fbx'],{name})[name],100,np.array(r['pivotCm']))
    return np.asarray(m.faces)[:,:,:3]
def tree(a):return BVHTree.FromPolygons(a.reshape(-1,3).tolist(),np.arange(a.size//3).reshape(-1,3).tolist(),all_triangles=True)
def rot(a,p,u,deg):return (a-p)@np.asarray(Matrix.Rotation(radians(deg),3,Vector(u))).T+p
def ease(t):x=np.clip(t,0,1);return x*x*(3-2*x)
def counts(a,b):return len(a.overlap(b))
rig=read(dirs[1]/'rig.json');H=np.array(rig['hinge']);axis=rig['axis'];C=np.array(rig['latch']);D=np.array(rig['pivots']['Cam'])
keys=['Vent937Cartridge','Vent937Thumb','Vent937Disconnect','Roof935Cover','Vent936Dogs','Vent936Guides','Vent936Cam','Vent936Pinion','Vent936Tray','Roof935Station']
cart,thumb,sw,lid,dogs,guides,cam,pinion,tray,station=[mesh('SM_K01_'+k) for k in keys]
facets=mesh('part_02484')
swc=np.array(read(dirs[2]/'mounts.json')['Disconnect'])
moving=tree(np.concatenate([cart,thumb,sw]));doors=[]
for q in np.linspace(0,1,49):
    angle=-78*ease((q-.16)/.84);g=50*ease(q/.16)
    parts=np.concatenate([lid,guides,rot(pinion,C,axis,-g),rot(cam,D,axis,g),dogs+[0,7.2*sin(radians(g)),0]])
    doors.append(counts(moving,tree(rot(parts,H,axis,angle))))
# Actual surrounding ship skin, the coaming and open cover. Receptacle contacts are intentional during the plug-in stroke.
op=tree(rot(parts,H,axis,-78))
region=lambda a:a[((a.max(1)>[-100,-349,307])&(a.min(1)<[-22,-219,369])).all(1)]
outer=tree(np.concatenate([region(station),region(facets)]))
base=tree(tray);shoe=[];air=[];thumb_clear=[];fullopen=[]
for q in np.linspace(0,1,61):
    cd=tree(cart+[0,0,16*ease(min(q*2,1))]+np.array([28,-105,30])*ease(max(q*2-1,0)))
    shoe.append(counts(cd,base));air.append(counts(cd,outer));fullopen.append(counts(cd,op));thumb_clear.append(counts(cd,tree(thumb+[0,-3.8,0])))
result={'lidVsInstalled49':doors,'cartridgeVsStationAndHull61':air,'cartridgeVsOpenLid61':fullopen,'cartridgeVsReleasedLatch61':thumb_clear,'cartridgeVsTrayIncludingMatingContacts61':shoe}
(out/'fit.json').write_text(json.dumps(result,indent=2))
for k,v in result.items(): print(k,max(v),[(i,n) for i,n in enumerate(v) if n][:8])
assert all(max(collisions)==0 for collisions in result.values())

