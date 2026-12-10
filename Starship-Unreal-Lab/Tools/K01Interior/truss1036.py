from pathlib import Path
import sys,json,numpy as np
from surface1030 import load_meshes
root=Path(__file__).resolve().parents[2]/'Automation/Evidence'
zone=root/'K01Interior1032'/sys.argv[1]
parts=json.loads((zone/'changes.json').read_bytes())['changes']
v,f=load_meshes(root/'K01Interior1030')['part_00197']
a,b,c=v[f].transpose(1,0,2)
b=b-a;c=c-a
den=b[:,0]*c[:,2]-c[:,0]*b[:,2]
den[np.abs(den)<1e-9]=np.nan
result=[]
for s in parts:
    if ' | Mess trusses | load spreader' not in s['object']:continue
    x=(s['boundsMin'][0]+s['boundsMax'][0])/2
    for z in (47,60,78):
        u=x-a[:,0];w=z-a[:,2]
        l=(u*c[:,2]-w*c[:,0])/den;m=(w*b[:,0]-u*b[:,2])/den
        q=a[:,1]+l*b[:,1]+m*c[:,1]
        y=float(np.min(q[(l>=0)&(m>=0)&(l+m<=1)&(q>0)]))
        g=y-s['boundsMax'][1]
        result.append(dict(x=x,z=z,innerWallY=y,backingPlateY=s['boundsMax'][1],gapCm=round(g,6)))
assert len(result)==6 and max(abs(r['gapCm']) for r in result)<.05,result
(zone/'truss.json').write_text(json.dumps(result,indent=2))
print('six readings cm:',[r['gapCm'] for r in result])
