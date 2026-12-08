from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parent))
from scan import *
from mathutils.bvhtree import BVHTree
from mathutils import Matrix,Vector
from math import radians, sin
rig=json.loads((out/'rig.json').read_bytes());rows=json.loads((out/'manifest.json').read_bytes())['parts']
def mesh(n):
    k='SM_K01_Vent936'+n;r=rows[k]
    src=g.io.source.batch_models(out/r['fbx'],{k})[k]
    return np.array(g.io.read_surface(src,100,np.array(r['pivotCm'])).faces)[:,:,:3]
def tree(a):
    return BVHTree.FromPolygons(a.reshape(-1,3).tolist(),np.arange(a.size//3).reshape(-1,3).tolist(),all_triangles=True)
def rot(p,origin,axis,deg):
    return (p-origin)@np.asarray(Matrix.Rotation(radians(deg),3,Vector(axis))).T+origin
def ease(x):x=np.clip(x,0,1);return x*x*(3-2*x)
blade=mesh('Blade');dogs=mesh('Dogs');tray=mesh('Tray')
# Select the two transverse keeper pins and their ears, omitting unrelated fittings.
m=(tray[:,:,0].min(1)>-115)&(tray[:,:,0].max(1)<-56)&(tray[:,:,1].min(1)<-249)&(tray[:,:,1].max(1)<-248)&(tray[:,:,2].min(1)>310)
m &= (np.max(abs(tray[:,:,0]+109),axis=1)<4.46)|(np.max(abs(tray[:,:,0]+62),axis=1)<4.46)
keeper=tree(tray[m])
minbox=blade.min((0,1))-15;maxbox=blade.max((0,1))+15
local=(~cut)&((p.max(1)>minbox)&(p.min(1)<maxbox)).all(1)
static=tree(p[local])
O=np.array(rig['shaft']);B=np.array(rig['rodPin']);P=np.array(rig['motorPin']);A=np.array(rig['shaftAxis'])
record=[]
for t in np.linspace(0,1,61):
    angle=-14.5*t
    q=rot(B,O,A,angle)
    d=7.2*sin(radians(50*ease(t/.16)))
    cap=rot(dogs+np.array([0,d,0]),np.array(rig['hinge']),rig['axis'],-78*ease((t-.16)/.84))
    record.append({'stroke':round(t,4),'keeperIntersections':len(keeper.overlap(tree(cap))),'bladeIntersections':len(static.overlap(tree(rot(blade,O,A,angle)))),'pinToPinCm':float(np.linalg.norm(q-P))})
data=dict(steps=len(record),releaseDisplacementCm=7.2*sin(radians(50)),keeperTriangles=int(m.sum()),staticHullTriangles=int(local.sum()),samples=record)
(out.parent/'sweep.json').write_text(json.dumps(data,indent=2))
print('STEPS',len(record),'KEEPER',m.sum(),max(a['keeperIntersections'] for a in record),'BLADE',max(a['bladeIntersections'] for a in record),'LENGTH',record[0]['pinToPinCm'],record[-1]['pinToPinCm'])
assert m.sum() and all(not a['keeperIntersections'] and not a['bladeIntersections'] for a in record)

