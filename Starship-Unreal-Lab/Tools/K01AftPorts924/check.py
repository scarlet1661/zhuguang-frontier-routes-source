"""Check the exported bores against the actual side skin, bell and side-bay neighbours."""
from pathlib import Path
import json,sys
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sites import ROOT,PORTS,src,models
OUT=ROOT/'Automation/Evidence/K01AftPorts924/model'
read=lambda p:json.loads(p.read_bytes())
mesh,trees=models()
rows=read(OUT/'manifest.json')['parts']
ports=read(OUT/'stations.json')
assert ports[:-2]==read(PORTS/'stations.json')
result={}
for key,row in rows.items():
    m=src.batch_models(OUT/row['fbx'],{key})[key]
    world=m['V']*[100,-100,100]+row['pivotCm']
    ids=m['corners'][src.triangles(m)]
    triangles=world[ids]
    trees[key]=BVHTree.FromPolygons(world.tolist(),ids.tolist(),all_triangles=True)
    slots=np.repeat(m['mat'],m['sizes']-2)
    metal=slots>=5
    active=triangles[metal]
    detail=BVHTree.FromPolygons(active.reshape(-1,3).tolist(),np.arange(active.size//3).reshape(-1,3).tolist(),all_triangles=True)
    skin=triangles[~metal]
    stocktree=BVHTree.FromPolygons(skin.reshape(-1,3).tolist(),np.arange(skin.size//3).reshape(-1,3).tolist(),all_triangles=True)
    # The inner ring and return meet the skin by design; petals must never break through it.
    petals=triangles[slots==5]
    p_tree=BVHTree.FromPolygons(petals.reshape(-1,3).tolist(),np.arange(petals.size//3).reshape(-1,3).tolist(),all_triangles=True)
    assert not p_tree.overlap(stocktree),'petals cross the retained host skin'
    overlaps={k:len(hit) for k,t in trees.items() if k!=key and (hit:=detail.overlap(t))}
    assert not overlaps,(key,overlaps)
    s=next(v for v in ports[-2:] if ('starboard' in v['name'])==(key=='part_02479'))
    p=np.array(s['exit']);axis=np.array(s['axis'])
    sampled=[]
    for radius in (0,.45,.70):
        for a in np.arange(40 if radius else 1)*np.pi/20:
            q=p+radius*(np.cos(a)*np.array([-30.,0,7])+np.sin(a)*np.array([3.3,0,13.6]))
            hits=sorted((h[3],k,h[2]) for k,t in trees.items() if (h:=t.ray_cast(q+axis*310,-axis,350))[0] is not None)
            d,k,i=hits[0]
            assert k==key and metal[i] and 309.<d<325.,(key,radius,a,k,d)
            sampled.append(d-310.)
    result[key]=dict(outsideRaysToNozzle=len(sampled),blocked=0,neighbourMeshIntersections=overlaps,petalSkinIntersections=0,
                     firstHitDepthCm=[round(min(sampled),2),round(max(sampled),2)])
(OUT/'clearance.json').write_text(json.dumps(result,indent=2))
print('EXPORTED OUTLETS',result)

