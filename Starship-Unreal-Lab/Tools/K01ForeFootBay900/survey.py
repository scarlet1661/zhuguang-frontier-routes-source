"""Measure the actual belly in ship centimetres, including the cabin floor."""
import sys, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent
LAB=TOOLS.parent
OUT=LAB/'Automation/Evidence'/HERE.name
sys.path.insert(0,str(TOOLS))
from K01ForeShoe893 import check as stock
def geometry():
    parts,piv=stock.load(TOOLS/'K01ForeShoe894')
    k=stock.KEY
    parts[k]=stock.site.fbx.batch_models(TOOLS/'K01ForeFootShip899/model'/(k+'.fbx'),{k})[k]
    rows=json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']
    batches={}
    for row in rows:
        name=row['id']
        if name in parts or 2214<=int(name[5:])<=2219:continue
        if np.all(np.array(row['boundsMin'])<[556,220,1]) and np.all(np.array(row['boundsMax'])>[382,85,-165]):
            batches.setdefault(row['fbx'],set()).add(name);piv[name]=row['origin']
    for batch,ids in batches.items():
        parts.update(stock.site.fbx.batch_models(LAB/'SourceData/FBX'/batch,ids))
    groups={}
    for k,raw in parts.items():
        if k.startswith('part_') and 2214<=int(k[5:])<=2219:continue
        t=stock.tris(raw,piv[k])
        local=t[((t.min(1)<[620,240,1])&(t.max(1)>[360,5,-170])).all(1)]
        if len(local):groups[k]=local
    return groups
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    groups=geometry()
    np.savez_compressed(OUT/'surround.npz',**groups)
    for k,t in groups.items():
        if k.startswith('part_0220') or k=='part_02212':print(k,t.min((0,1)),t.max((0,1)))
    trees={k:stock.tree(t) for k,t in groups.items() if k not in ('part_02205','part_02206','part_02212')}
    for y in range(105,211,10):
        line=[]
        for x in range(395,546,10):
            ray=[(round(hit[0][2]),k) for k,tree in trees.items() if (hit:=tree.ray_cast(Vector((x,y,-170)),Vector((0,0,1)),180))[0] is not None]
            line.append('%4s'%(min(ray)[0] if ray else '-'))
        print(y,' '.join(line))
    print('keys',list(groups),flush=True)
if __name__=='__main__':main()

