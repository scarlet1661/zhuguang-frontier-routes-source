"""Trace the communications cradle into the current K01 side wall, with retained hull faces included."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import door_glass_clearance as fit


root=fit.EVIDENCE.parent
fit.NATIVE=root/'native-r11'
original=json.loads((fit.SOURCE/'import-manifest.json').read_bytes())['parts']
retired=set(json.loads((root/'native-r10/shipping-flightdeck.json').read_bytes())['retire'])
corners=np.asarray([[509.,195.,121.],[584.,360.,201.]])
def nearby(box):
    return np.all(box[0]<=corners[1]) and np.all(corners[0]<=box[1])
rows=[r for r in original if r['id'] not in retired and nearby([r['boundsMin'],r['boundsMax']])]
stock=fit.native_triangles(rows)
reopen=json.loads((fit.EVIDENCE.parents[1]/'Cabin608/native/reopen.json').read_bytes())
for k,v in reopen.items():
    if k in stock:
        origin=next(r['origin'] for r in rows if r['id']==k)
        lod=v['lods'][0]
        stock[k]=np.asarray(lod['positions'])[np.asarray(lod['indices']).reshape(-1,3)]+origin
geometry={**stock,**{r['object']:t for r,t in fit.candidate_triangles() if nearby(fit.bounds(t))}}
trees={name:fit.tree(tris) for name,tris in geometry.items()}
def rays(x,z):
    found=[]
    for name,tree in trees.items():
        y=195.
        while y<360:
            hit,n,idx,d=tree.ray_cast(Vector([x,y,z]),Vector([0,1,0]),360-y)
            if hit is None:break
            found.append([round(hit.y,3),name,round(n.y,3)])
            y=hit.y+.003
    return sorted(found)
points=[(534.1,143.),(561.95,143.),(548.,142.),(548.,179.),(519.,154.),(577.,154.),(538.,163.)]
out={f'{x},{z}':rays(x,z) for x,z in points}
(root/'craft-r11/headset-wall-rays.json').write_text(json.dumps(out,indent=1),encoding='utf-8')
for (_,hits) in out.items():print(_,[(h[0],h[1]) for h in hits if h[0]>219][:16])
