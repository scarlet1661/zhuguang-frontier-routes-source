import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Port18Study import shoulder_site as s
from mathutils.bvhtree import BVHTree
OUT=HERE.parents[1]/'Automation/Evidence/K01RoofLadder931'
def load():
    _,trees=s.load_site()
    for d,k in [('K01AftWell929/model','SM_K01_ForwardShell829'),('K01Port18Study/client-model-r1','part_02484'),('K01KeelEdge928/model','batch_013_part_02483')]:
        folder=OUT.parent/d;r=json.loads((folder/'manifest.json').read_bytes())['parts'][k]
        raw=s.src.batch_models(folder/r['fbx'],{k})[k]
        v=raw['V']*[100,-100,100]+r['pivotCm']
        trees[k.removeprefix('batch_013_')]=BVHTree.FromPolygons(v.tolist(),raw['corners'][s.src.triangles(raw)].tolist(),all_triangles=True)
    return trees
def hits(trees,o,d):
    found=[]
    for k,t in trees.items():
        p,n,i,dist=t.ray_cast(o,d,2000)
        if p is not None:found.append((dist,k,tuple(np.round(p,2))))
    return sorted(found)
if __name__=='__main__':
    t=load()
    for x in (130,260,365,460):
        print('X',x)
        for z in (-110,-96,-80,-60,-40,-20,0,20,40,60,90,130,165,200,260,295,310,330):
            print(z, [(k,p[1]) for _,k,p in hits(t,(x,-800,z),(0,1,0))[:2]])
        print('Roof',[(y,[(k,p[2]) for _,k,p in hits(t,(x,y,800),(0,0,-1))[:1]]) for y in (-370,-350,-330,-310,-290,-270,-245,-220,-190)])

