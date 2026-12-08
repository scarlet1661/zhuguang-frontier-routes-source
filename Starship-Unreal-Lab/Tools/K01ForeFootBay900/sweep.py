"""Independent geometry sweep of the exported rigid parts against the measured bay."""
from pathlib import Path
import json,math
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
BAY=np.array([596.,180.,-45.6])
def motion(land):
    def ramp(a,b):
        v=np.clip((land-a)/(b-a),0,1);return v*v*(3-2*v)
    # Solve for the original extended rubber centre using the shoe's axle height.
    end=np.array([445.,180.,-163.5+11.5])-BAY
    final=math.atan2(-end[2],-end[0])
    angle=math.radians(2.2)+(final-math.radians(2.2))*ramp(.22,.43)
    reach=41.8+(np.linalg.norm(end)-41.8)*ramp(.43,1.)
    c,s=math.cos(angle),math.sin(angle)
    rot=np.array([[c,0,-s],[0,1,0],[s,0,c]])
    d=np.array([-c,0,-s]);ident=np.eye(3)
    poses={'Mount':(ident,BAY),'Shoe':(ident,BAY+d*reach)}
    for i in range(6):poses['Stage'+str(i)]=(rot,BAY+d*(reach-38.5)*i/5.)
    for sgn,name in ((1,'DoorIn'),(-1,'DoorOut')):
        a=-sgn*math.radians(84)*ramp(0.,.22);c,s=math.cos(a),math.sin(a)
        poses[name]=(np.array([[1,0,0],[0,c,-s],[0,s,c]]),np.array([561.,180.-sgn*40.1,-60.72]))
    return poses
def surroundings():
    return {k:v for k,v in np.load(OUT/'surround.npz').items() if k not in ('part_02205','part_02206','part_02212')}
def tree(t):
    return BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
def bounds(t):return np.array([t.min((0,1)),t.max((0,1))])
def overlap(a,b):return np.all(a[0]<=b[1]) and np.all(b[0]<=a[1])
def main():
    meshes=dict(np.load(OUT/'groups.npz'))
    hull=surroundings();fixed={k:(bounds(t),tree(t)) for k,t in hull.items()}
    bad={};allowed={};rows=[]
    for step in range(201):
        l=step/200.;p=motion(l)
        scene={k:t@p[k][0].T+p[k][1] for k,t in meshes.items()}
        v={k:(bounds(t),tree(t)) for k,t in scene.items()}
        def record(k,j,target,allow=False):
            a,ta=v[k];b,tb=target
            if overlap(a,b) and ta.overlap(tb):
                (allowed if allow else bad).setdefault(k+' / '+j,[]).append(step)
        for k in v:
            for j,t in fixed.items():record(k,j,t,k=='Mount' and j=='part_02484')
        keys=list(v)
        for n,k in enumerate(keys):
            for j in keys[n+1:]:
                pair=set((k,j))
                allow=pair=={'Mount','Stage0'} or pair=={'Stage5','Shoe'}
                record(k,j,v[j],allow)
        if step in (0,22,44,86,120,200):
            rows.append(dict(landing=l,shoe=bounds(scene['Shoe']).tolist(),door=bounds(scene['DoorOut']).tolist()))
        if step==0:
            packed=bounds(np.concatenate([t for k,t in scene.items() if not k.startswith('Door') and k!='Mount']))
            closedTop=max(v[k][0][1,2] for k in ('DoorIn','DoorOut'))
            doorGap=packed[0,2]-closedTop
            assert doorGap>0 and packed[1,2]<-38.5
    report=dict(samples=201,foreignTriangleContacts={k:[min(s),max(s)] for k,s in bad.items()},
      designedContacts={k:[min(s),max(s)] for k,s in allowed.items()},apertureBoundsXY=[[512,138],[610,222]],
      skinZ=-61.5,wellCeilingZ=-38.5,cabinFloorUndersideZ=-35.,packedMovingBounds=packed.tolist(),
      closedGearAboveHighestDoorRibCm=float(doorGap),minimumTubeOverlapCm=35-(np.linalg.norm([151,106.4])-38.5)/5,
      poses=rows)
    (OUT/'sweep.json').write_text(json.dumps(report,indent=2));print('sweep',report['foreignTriangleContacts'],doorGap,flush=True)
    assert not bad and abs(rows[-1]['shoe'][0][2]+163.5)<.015
if __name__=='__main__':main()

