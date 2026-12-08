"""Compare the real level against the frozen locker and its reserved hand/box sweep (cm)."""
from pathlib import Path
import gzip
import json
import math
import numpy as np

lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/Locker331'
package=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-011-repair-kit-locker-v1/staging-p0'
design=json.loads((package/'data/kit.json').read_bytes())
with gzip.open(out/'map-tris.json.gz','rt') as f:
    pieces=json.load(f)
tri=np.concatenate([p['tris'] for p in pieces])
ids=np.repeat(np.arange(len(pieces)),[len(p['tris']) for p in pieces])
pose=design['placement']
angle=math.radians(pose['ueYawDeg'])
axes=np.array([[math.cos(angle),math.sin(angle),0],[-math.sin(angle),math.cos(angle),0],[0,0,1]])
local=(tri-np.array(pose['ueOrigin']))@axes.T

def hits(lo,hi):
    lo=np.array(lo); hi=np.array(hi)
    keep=np.where(((local.max(axis=1)>=lo)&(local.min(axis=1)<=hi)).all(axis=1))[0]
    if not keep.size:
        return []
    q=local[keep]-(lo+hi)/2
    half=(hi-lo)/2
    edges=q-np.roll(q,1,axis=1)
    normals=[np.cross(edges[:,0],edges[:,1])]
    for edge in edges.transpose(1,0,2):
        normals.extend(np.cross(edge,axis) for axis in np.eye(3))
    good=np.ones(len(keep),dtype=bool)
    for a in normals:
        proj=np.einsum('nij,nj->ni',q,a)
        radius=np.abs(a)@half
        good &= (proj.min(axis=1)<=radius+1e-7)&(proj.max(axis=1)>=-radius-1e-7)
    return [pieces[i]['name'] for i in sorted(set(ids[keep[good]]))]

def box(b):
    return hits(b[::2],b[1::2])

def evaluate(offset=(0,0,0)):
    d=np.tile(offset,2).reshape(2,3).T.ravel()
    solids={p['name']:box(np.array(p['boxCm'])+d) for p in design['locker']['parts']}
    picks={}
    for s in design['locker']['slots']:
        # Include the box from rest through the lift and pull, not just the free space outside.
        loc=np.array(s['kitOriginLocal'])+offset
        b=design['pieces']['SM_RepairKit']['boundsCm']
        picks[str(s['index'])]=hits(loc+b[0],loc+b[1]+[48,0,1])
        space=s['clearanceLocal']
        picks['outside'+str(s['index'])]=hits(np.array(space['min'])+offset,np.array(space['max'])+offset)
    return {'cabinet':{k:v for k,v in solids.items() if v},'withdrawal':{k:v for k,v in picks.items() if v}}

if __name__=='__main__':
    result=evaluate()
    floor=hits([-24,-19,-4],[24,19,0])
    assert any('contact_0131' in n or 'part_00760' in n for n in floor),floor
    report=dict(task='MAIN331',placement=pose,surfaces=len(pieces),triangles=len(tri),result=result,floorControl=floor,
                passed=not any(result.values()))
    (out/'placement.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(result, floor)
