"""Read ship-space surfaces around each original K-01 landing bay."""
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
LAB = TOOLS.parent
OUT = LAB/'Automation/Evidence'/HERE.name
sys.path.insert(0,str(TOOLS))
from K01ForeShoe893 import check as stock
from K01DoorBeads917 import doors

FORE = (561,180)
REAR = (-802,340)
OLD = [2177,2183,2184,*range(2186,2192),2194,2195,*range(2197,2203),
       2205,2206,2212,*range(2214,2220),2222,2223,*range(2225,2231)]

def near(t,x,y):
    return t[((t.min(1)<[x+105,y+80,-15])&(t.max(1)>[x-105,y-80,-170])).all(1)]

def scene():
    out=OUT/'bay-scene.npz'
    if out.exists():
        return dict(np.load(out))
    parts,piv=stock.load(TOOLS/'K01ForeShoe894')
    k=stock.KEY
    parts[k]=stock.site.fbx.batch_models(TOOLS/'K01ForeFootShip899/model'/(k+'.fbx'),{k})[k]
    rows=json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']
    batches={}
    for r in rows:
        k=r['id']
        if k in parts or int(k[5:]) in OLD:continue
        if any(np.all(np.array(r['boundsMin'])<[x+105,s*y+80,-15]) and
               np.all(np.array(r['boundsMax'])>[x-105,s*y-80,-170]) for x,y in (FORE,REAR) for s in (1,-1)):
            batches.setdefault(r['fbx'],set()).add(k)
            piv[k]=r['origin']
    for batch,ids in batches.items():
        parts.update(stock.site.fbx.batch_models(LAB/'SourceData/FBX'/batch,ids))
    groups={}
    for k,raw in parts.items():
        if k.startswith('part_') and int(k[5:]) in OLD:continue
        t=stock.tris(raw,piv[k])
        sub=[near(t,x,s*y) for x,y in (FORE,REAR) for s in (1,-1)]
        t=np.unique(np.concatenate(sub),axis=0)
        if len(t):groups[k]=t
    OUT.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out,**groups)
    return groups

def gear():
    base=TOOLS/'K01ForeGear915/model'
    return {n:doors.triangles(base if not n.startswith('Door') else TOOLS/'K01DoorBeads917/model','SM_K01_Box_'+n)
            for n in doors.sample.base.NAMES if (base/('SM_K01_Box_'+n+'.fbx')).exists() or n in ('DoorIn','DoorOut')}

def survey():
    groups=scene()
    for x,y in [FORE,(561,-180),REAR,(-802,-340)]:
        trees={k:stock.tree(a) for k,t in groups.items() if len(a:=near(t,x,y))}
        print('BAY',x,y, 'parts',list(trees))
        for dx,dy in [(0,0),(-48,-39),(48,39),(0,-48),(0,49),(65,0),(-75,0),(0,65)]:
            hits=[]
            for k,b in trees.items():
                z=-172.
                while (q:=b.ray_cast((x+dx,y+dy,z),(0,0,1),max(.001,-12-z))[0]) is not None:
                    hits.append((round(q.z,1),k));z=q.z+.02
                    if z>=-12:break
            print(dx,dy,sorted(hits))
    for n,t in gear().items():
        r,p=doors.sample.motion(0)[n];g=t@r.T+p
        print('packed',n,g.min((0,1)),g.max((0,1)))

if __name__=='__main__':survey()
