"""Find clear shoulder skin between the main drive bell and the service bay."""
from pathlib import Path
import sys
import math
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/K01Port18Study'))
from shoulder_site import load_site,src
from mathutils.bvhtree import BVHTree

SKINS=ROOT/'Tools/K01CowlCrease875/model'
SHOULDERS=ROOT/'Tools/K01RubRail887/model'
PORTS=ROOT/'Automation/Evidence/K01Port18Study/client-model-r1'

def models():
    meshes,trees=load_site()
    for folder,keys in ((SKINS,['part_02478','part_02479']),(SHOULDERS,['part_02487','part_02488']),
                        (PORTS,list(json.loads((PORTS/'manifest.json').read_bytes())['parts']))):
        rows=json.loads((folder/'manifest.json').read_bytes())['parts']
        for k in keys:
            row=rows[k]; m=src.batch_models(folder/row['fbx'],{k})[k]
            pivot=np.array(row['pivotCm'])
            meshes[k]=(m,pivot)
            world=m['V']*[100,-100,100]+pivot
            trees[k]=BVHTree.FromPolygons(world.tolist(),m['corners'][src.triangles(m)].tolist(),all_triangles=True)
    return meshes,trees

if __name__=='__main__':
    _,trees=models()
    for z in (65,108,148,185,212,245):
        result=[]
        for x in range(-1090,-589,25):
            block=[]
            for sign in (-1,1):
                hits=[]
                for key,tree in trees.items():
                    if key in {f'part_{i:05}' for i in range(2525,2531)}:continue
                    p,n,_,d=tree.ray_cast((x,sign*800,z),(0,-sign,0),600)
                    if p is not None:hits.append((d,key,abs(n.y),abs(p.y)))
                block.append(min(hits) if hits else (0,'-',0,0))
            if all(b[1]=='part_02484' and b[2]>.65 for b in block):
                result.append((x,round(block[0][3]),round(block[1][3])))
            if z in (108,185,212) and x in (-1040,-990,-940,-890,-840,-790,-740,-690,-640):
                print(x,z,[(b[1],round(b[2],2),round(b[3])) for b in block])
        print(z,result,flush=True)

