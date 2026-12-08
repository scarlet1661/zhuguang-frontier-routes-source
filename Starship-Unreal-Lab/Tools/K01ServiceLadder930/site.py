"""Inspect the original locked MAIN929 port-side camera in ship centimetres."""
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Port18Study import shoulder_site as s
from K01Nozzle832.model import build as io
import json
E=HERE.parents[1]/'Automation/Evidence'
def read(p):return json.loads(p.read_bytes())
def locate():
    ms,trees=s.load_site()
    folder=E/'K01AftWell929/model'; key='SM_K01_ForwardShell829'
    row=read(folder/'manifest.json')['parts'][key]
    src=s.src.batch_models(folder/row['fbx'],{key})[key]
    xyz=src['V']*[100,-100,100]+row['pivotCm']
    trees[key]=BVHTree.FromPolygons(xyz.tolist(),src['corners'][s.src.triangles(src)].tolist(),all_triangles=True)
    for x in [280,370,460,550,640,700]:
        for z in [155,210,260]:
            print(x,z,[(k,np.round(p,1).tolist()) for d,k,i,p in s.picks(trees,x+513,z+197)[:4]])
if __name__=='__main__':locate()

