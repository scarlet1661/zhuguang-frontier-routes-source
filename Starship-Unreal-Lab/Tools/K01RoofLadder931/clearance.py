"""Check the closed compartments against the actual clipped cover and rack back."""
import json,sys,math
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Port18Study import shoulder_site as s
out=here.parents[1]/'Automation/Evidence/K01RoofLadder931'
new=out/'model';old=out.parent/'K01ServiceLadder930/model'
def mesh(folder,key):
    row=json.loads((folder/'manifest.json').read_bytes())['parts'][key]
    raw=s.src.batch_models(folder/row['fbx'],{key})[key]
    return raw['V']*[100,-100,100], raw['corners'][s.src.triangles(raw)]
lid,faces=mesh(new,'SM_K01_RoofLid')
hinge=np.array(json.loads((out/'layout.json').read_bytes())['hinge'])
wall=BVHTree.FromPolygons((lid+hinge).tolist(),faces.tolist(),all_triangles=True)
co,si=math.cos(math.pi/6),math.sin(math.pi/6)
rot=np.array([[1,0,0],[0,co,-si],[0,si,co]])
inward=rot[:,1]
data={}
for label,asset,x,scale in [('右控制器','Controller',197,[.72,.8,.77]),('中间备件','Controller',236,[.72,.8,.77]),('泵','Pump',275,[.65,.65,.65])]:
    v,_=mesh(old,'SM_K01_Service'+asset)
    p=(v*scale)@rot.T+[x,-323.3222,-33.0635]
    if asset=='Pump':p+=1.5*inward
    gaps=[]
    for q in p:
        hit,*_=wall.ray_cast((q+50*inward).tolist(),(-inward).tolist(),150.)
        if hit is None:raise ValueError((label,q.tolist()))
        gaps.append(float(np.dot(q-np.array(hit),inward)))
    rack=25.8-max(((p-hinge)@rot)[:,1])
    assert min(gaps)>1 and rack>0,(label,min(gaps),rack)
    data[label]={'checkedVertices':len(v),'minToClosedCoverCm':round(min(gaps),3),'minToRearWallCm':round(rack,3)}
(out/'compartment-clearance.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
print(data)

