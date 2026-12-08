"""Original Shipping lens: can both edges of the real return be seen and how wide is it?"""
import json
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

LAB=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(LAB/'Tools/K01LowRidgeA1'),str(LAB/'Tools/K01FacetedShell828')]
from check_mesh import Roof,KEY,k1_fbx
from rail_rays import EYES
from review_model import load

out=LAB/'Automation/Evidence/K01LowRidgeA1'/('model-r3c' if '--r3c' in sys.argv else 'model-r3b')
meta=json.loads((out/'geometry.json').read_bytes())
stations=np.array(meta['sideShoulderHem']['stations'])
eye0=np.array(EYES['side'])
rot=np.deg2rad([-8.435337,-120.825222])
p,yaw=rot
forward=np.array([np.cos(p)*np.cos(yaw),np.cos(p)*np.sin(yaw),np.sin(p)])
right=np.array([-np.sin(yaw),np.cos(yaw),0.])
up=np.cross(forward,right)
fl=960/np.tan(np.deg2rad(38))
def uv(v):
    d=v-eye0
    return np.array([960+fl*np.dot(d,right)/np.dot(d,forward),540-fl*np.dot(d,up)/np.dot(d,forward)])
sys.argv.append('--stern-r1')
rows,parts,_,_=load()
for f in (LAB/'Tools/K01ShoulderD2/geometry/r2/fbx').glob('*.fbx'):
    parts.update(k1_fbx.batch_models(f,{f.stem}))
parts[KEY]=k1_fbx.batch_models(out/'fbx/part_02484.fbx')[KEY]
r=Roof(parts[KEY],rows[KEY]['origin'])
tri=[];owner=[]
for key,m in parts.items():
    v=m['V']*[100,-100,100]+rows[key]['origin']
    f=v[m['corners'][k1_fbx.triangles(m)]]
    tri.extend(f);owner.extend([key]*len(f))
tri=np.array(tri)
tree=BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True)
def points(x):
    e=np.interp(x,stations[:,0],stations[:,1])
    ys=[e+3.5,e+29.5]
    return [np.array([x,y,r.hit(x,y)]) for y in ys]
def block(v):
    d=v-eye0;dist=np.linalg.norm(d); hit=tree.ray_cast(Vector(eye0),Vector(d/dist),dist-.04)
    return None if hit[0] is None else [owner[hit[2]],round(float(dist-hit[3]),3),[round(z,2) for z in hit[0]]]
data=[]
for x in np.arange(-786.,631.,12.):
    a,b=points(x)
    a0=uv(a);b0=uv(b)
    tangent=uv(points(x+.2)[0])-uv(points(x-.2)[0])
    tangent/=np.linalg.norm(tangent)
    thickness=abs(np.dot(b0-a0,[-tangent[1],tangent[0]]))
    blocked=[block(a),block(b)]
    data.append(dict(x=x,visible=[k is None for k in blocked],occluders=blocked,projectedThicknessPx=round(thickness,3),
                 upperPx=a0.round(2).tolist(),lowerPx=b0.round(2).tolist()))
fwd=[v for v in data if -105<=v['x']<=550]
both=[v for v in data if all(v['visible'])]
report=dict(scope='Main hull + batch013 external parts with MAIN828/D2/B827 overrides; actual side camera 1920x1080',
            stepCm=12,visibleBoth=len(both),samples=len(data),betweenDoorAndWindscreen=dict(visibleBoth=sum(all(v['visible']) for v in fwd),
                  samples=len(fwd),minThicknessPx=min(v['projectedThicknessPx'] for v in fwd if all(v['visible'])),
                  medianThicknessPx=round(float(np.median([v['projectedThicknessPx'] for v in fwd if all(v['visible'])])),3)),
            sections=data)
(out/'hem-sight.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print({k:v for k,v in report.items() if k!='sections'})
