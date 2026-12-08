"""Inspect the exported display mesh seating and clearance through the existing animation."""
import json
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01RoofTurret842R2.model import check as previous

f=previous.fit
doc=f.read(HERE/'manifest.json')
arm,_=f.triangles(HERE,f.KEY)
near=arm[:doc['nearTriangles']]
far=arm[len(near):len(near)+doc['farTriangles']]
deck,_=f.triangles(HERE,'SM_K01Def_yaw')
z=deck[:,:,2].max()
vertices=np.unique(deck[np.isclose(deck[:,:,2],z,atol=1e-5)][:,:2].round(4),axis=0)
# The top includes screw recesses. Take the convex outer boundary only.
def hull(points):
    seq=sorted(map(tuple,points))
    def side(points):
        out=[]
        for v in points:
            while len(out)>1:
                a,b=out[-2:]
                if (b[0]-a[0])*(v[1]-b[1])-(b[1]-a[1])*(v[0]-b[0])>0: break
                out.pop()
            out.append(v)
        return out
    return np.asarray(side(seq)[:-1]+side(seq[::-1])[:-1])

cap=hull(vertices)
feet={key:previous.foot(v,cap,z) for key,v in [('broad',near),('far',far)]}
source_head,_=f.triangles(HERE,'SM_K01Def_carrier')
body=source_head[np.abs(source_head[:,:,1]).max(1)<21.41]
moving=np.ascontiguousarray(np.concatenate((body,f.original.turret()[0]['barrels']-[-300.,0.,473.])))
static=np.ascontiguousarray(np.concatenate((near,far))-[0,0,70])
calc=f.native_function()
samples=[]
for angle in np.r_[-7.2,np.arange(-7.,76.,1.)]:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    m=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    dist,i,j=calc(np.ascontiguousarray(static@m.T),moving)
    samples.append((dist,angle,i,j))
minimum,angle,i,j=min(samples)
uncertainty=2*np.linalg.norm(static[:,:,[0,2]],axis=2).max()*np.sin(np.deg2rad(.25))
report=dict(feet=feet,minimum=float(minimum),at=float(angle),continuousLowerCm=float(minimum-uncertainty),
            nearSilhouette=previous.scan(near),meshHash={k:v['sha256'] for k,v in doc['parts'].items()})
print(json.dumps(report),flush=True)
if minimum<=uncertainty:
    print('nearest static tri',static[i]+[0,0,70],flush=True)
assert minimum>uncertainty and all(-.05<t['heightEmbedCm']<.3 and t['edgeClearanceCm']>0 for t in feet.values())
out=TOOLS.parent/'Automation/Evidence/K01RoofTurret842R3/geometry'
out.mkdir(parents=True,exist_ok=True)
(out/'fit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
