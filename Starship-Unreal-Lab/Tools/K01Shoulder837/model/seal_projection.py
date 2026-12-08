from pathlib import Path
import sys,json
from collections import Counter
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check as C
P=C.P
rows,geometry=P.installed()
after=json.loads((HERE/'manifest.json').read_bytes())['parts']
for k,r in after.items():
    geometry[k]=P.FBX.batch_models(HERE/r['fbx'],{k})[k]
tree,ids=P.M.tree(rows,geometry)
cap=json.loads((HERE.parents[2]/'Automation/Evidence/K01Shoulder836/shipping/after/1080/captures.json').read_bytes())
frame=next(a for a in cap['samples'] if a['file']=='shoulder-service.png')
def vec(s):return [float(v.split('=')[1]) for v in s.split()]
eye=Vector(vec(frame['camera']))
pitch,yaw,_=np.radians(vec(frame['rotation']))
f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
right=np.array([-np.sin(yaw),np.cos(yaw),0]);up=np.cross(f,right)
scale=960/np.tan(np.radians(frame['fov']/2))
report={}
for x in [675,850,1075]:
    slots=[]
    for y in range(280,440):
        ray=Vector(f+right*(x+.5-960)/scale-up*(y+.5-540)/scale).normalized()
        p,_,i,_=tree.ray_cast(eye,ray)
        slots.append(ids[i][1] if i is not None else '?')
    spans=[i+280 for i,k in enumerate(slots) if k in ('K01_Plenum','K01_CastSlate')]
    spans=[v for v in spans if 300<v<390]
    print(x,spans,Counter(slots))
    assert spans and max(spans)-min(spans)+1==len(spans)
    report[x]=dict(y=[min(spans),max(spans)],sealPixels=len(spans))
(HERE/'hem-projection.json').write_text(json.dumps(dict(shot=frame['file'],darkSeal=report),indent=2),encoding='utf8')

