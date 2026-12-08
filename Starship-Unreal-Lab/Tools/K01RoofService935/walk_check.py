"""Cross-check scripted climb against the solids representing the new station."""
import json
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01RoofService935'
data=json.loads((out/'model/route.json').read_bytes())
p=np.asarray(data['ascent']);w=np.asarray(data['walk'])
boxes=[([259,-301,325.65],[35,32,2]),([340,-341,309.45],[14,11,2]),([307,-332,317.55],[17,14,2])]
for path in [p,w]:
 q=np.concatenate([x+(y-x)*np.linspace(0,1,300)[:,None] for x,y in zip(path,path[1:])])
 for ctr,size in boxes:
  c=np.array(ctr);e=np.array(size)
  closest=q.copy();closest[:,2]=np.clip(c[2],q[:,2]+32,q[:,2]+146)
  sep=np.linalg.norm(np.maximum(abs(closest-c)-e,0),axis=1)-32
  print(ctr,round(sep.min(),2),q[sep.argmin()].round(2).tolist())
