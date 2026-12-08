"""Locate the existing crusher transfer hood in the recorded berth view (CPU pixel centres)."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

lab=Path(__file__).resolve().parents[2]
ev=lab/'Automation/Evidence'
out=ev/'CrewLayout628'
def read(path):return json.loads(path.read_bytes())
def mesh(tris):
    pts=tris.reshape(-1,3)
    return BVHTree.FromPolygons(pts.tolist(),np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
spec=read(ev/'Transfer622/clear/blockout.json')
with np.load(spec['siteFile']) as store:
    scene={k:store[k] for k in store}
scene['foundation574/rock00']=np.load(ev/'Rim621/candidate-rim.npy')
scene['northWall']=np.array(spec['vertices'])[spec['faces']]
scene['berth'][:,:,2]=-1.655
package=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/candidate-connections-p1'
info=read(package/'reports/build-report.json')['pieces']['belt_mine/001']
names=[m['name'] for m in info['members']]
assert names[:5]==['transfer-hood',*[f'collar-{k}' for k in range(4)]]
# j5_build.prism emits eight side quads and two octagonal caps per member.
ntri=8*2+2*(8-2)
assert info['trianglesBefore']+ntri*len(names)==len(scene['001'])==info['trianglesAfter']
start=info['trianglesBefore']
hood=scene['001'][start:start+5*ntri]
ht=mesh(hood)
hits=ht.overlap(mesh(scene['002']))
cam=spec['cameras']['berth-wide']
eye=np.array(cam['eye'])
axes=np.array(cam['basis'])
focal=640/np.tan(np.deg2rad(cam['fov']/2))
p=(hood.reshape(-1,3)-eye)@axes.T
xy=p[:,1:]/p[:,:1]*[focal,-focal]+[640,360]
lo=np.floor(xy.min(0)).astype(int)
hi=np.ceil(xy.max(0)).astype(int)
stats={}
for name in ('MAIN624','MAIN628'):
    if name=='MAIN628':
        old=read(lab/'Content/World428/Data/assembly.json')['pieces']
        for k,row in read(out/'layout.json')['rows'].items():
            orig=next(r for r in old if r['id']==row['id'])
            def basis(r):return np.array([r[a+'AxisUe'] for a in 'xyz'])
            scene[k]=(scene[k]-np.array(orig['locationUeCm'])/100)@basis(orig).T@basis(row)+np.array(row['locationUeCm'])/100
    world=mesh(np.concatenate(list(scene.values())))
    ends=np.cumsum([len(v) for v in scene.values()])
    owners=Counter()
    for y in range(max(0,lo[1]),min(720,hi[1])):
        for x in range(max(0,lo[0]),min(1280,hi[0])):
            ray=Vector(axes[0]+((x+.5-640)*axes[1]-(y+.5-360)*axes[2])/focal).normalized()
            if ht.ray_cast(Vector(eye),ray)[2] is None:continue
            idx=world.ray_cast(Vector(eye),ray)[2]
            key=int(np.searchsorted(ends,idx,side='right'))
            row=list(scene)[key]
            face=idx-(ends[key-1] if key else 0)
            owners['joint' if row=='001' and start<=face<start+len(hood) else row]+=1
    stats[name]=dict(owners)
result=dict(bounds720=[*lo.tolist(),*hi.tolist()],targetPixelOwners=stats,crusherIntersectingParts=sorted({names[i//ntri] for i,j in hits}),
            note='Site triangles, two-sided rays at original 720p camera. Before HUD and vessel occlusion; not a player legibility score.')
(out/'transfer-joint.json').write_bytes(json.dumps(result,ensure_ascii=False,indent=2).encode())
print(result)
