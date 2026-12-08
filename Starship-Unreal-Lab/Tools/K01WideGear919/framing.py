"""Pick low cameras by visible surface samples on the four distinct feet and doors."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'K01FourGear918'))
import fit
from K01FourGear918.sweep import rear_pose

scene,piv=fit.stock.load(fit.TOOLS/'K01ForeShoe894')
k=fit.stock.KEY
scene[k]=fit.stock.site.fbx.batch_models(fit.TOOLS/'K01ForeFootShip899/model'/(k+'.fbx'),{k})[k]
static=[fit.stock.tris(v,piv[n]) for n,v in scene.items() if not (n.startswith('part_') and int(n[5:]) in fit.OLD)]
pod=fit.doors.triangles(fit.HERE/'model','SM_K01_AftBayCassette')
for s in (1,-1):static.append(pod*[1,s,1]+[-1363,160*s,-57])
body=np.concatenate(static)
kit=fit.gear()

def objects(t):
    points=[body];witness=[]
    for rear in (False,True):
        for side in (-1,1):
            poses=rear_pose(t) if rear else fit.doors.sample.motion(t)
            probes=[]
            for n,g in kit.items():
                r,l=poses[n]
                tr=(g@r.T+l)*[1,side,1]+([-1363,160*side,-57] if rear else [0,0,0])
                points.append(tr)
                if t and n=='Shoe':
                    vertices=tr.reshape(-1,3);a,b=vertices.min(0),vertices.max(0)
                    probes.extend([[x,y,a[2]+.6] for x in np.linspace(a[0]+5,b[0]-5,8) for y in np.linspace(a[1]+5,b[1]-5,7)])
                elif not t and n.startswith('Door'):
                    a,b=tr.min((0,1)),tr.max((0,1))
                    probes.extend([[x,y,a[2]+.1] for x in np.linspace(a[0]+2,b[0]-2,8) for y in np.linspace(a[1]+2,b[1]-2,4)])
            witness.append(np.array(probes))
    return fit.stock.tree(np.concatenate(points)),witness

land=objects(1.); shut=objects(0.)
def coverage(eye,entry):
    tree,groups=entry
    vis=[]
    for group in groups:
        seen=0
        for p in group:
            dist=np.linalg.norm(p-eye)
            hit=tree.ray_cast(eye,(p-eye)/dist,dist+.5)
            if hit[3] is None or dist-hit[3]<12:seen+=1
        vis.append(round(seen/len(group),2))
    return vis

for sign,side in [(1,-1),(-1,1)]:
    best=[]
    for deg in range(12,62,3):
        an=np.radians(deg);eye=np.array([sign*2450.*np.cos(an),side*2450.*np.sin(an),-154.])
        a=coverage(eye,land);b=coverage(eye-[0,0,1320],land);c=coverage(eye-[0,0,1320],shut)
        score=min(b+c)+.08*sum(b+c)+.03*sum(a)
        best.append((round(score,3),deg,eye.round(1).tolist(),a,b,c))
    print('FRONT' if sign>0 else 'AFT',sorted(best,reverse=True)[:5])
