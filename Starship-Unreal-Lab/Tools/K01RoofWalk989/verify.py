"""Measure the two exported walkway meshes, including the spaces between support vertices."""
from pathlib import Path
import sys, json
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01RoofWalk989.model import read, out, old, row, zskin

def spatial(folder,record):
    raw,p=read(folder,record)
    return BVHTree.FromPolygons(p.tolist(),raw['corners'].reshape(-1,3).tolist(),all_triangles=True)
before=spatial(old,row)
after=spatial(out,json.loads((out/'station.json').read_bytes()))

def height(tree,x,y):
    point=tree.ray_cast((x,y,650),(0,0,-1))[0]
    assert point is not None,(x,y)
    return point.z

walking=[]
for x in np.arange(-131.63,230,1.7):
    for y in np.arange(-310.66,-265.5,1.81):
        walking.append(abs(height(before,x,y)-height(after,x,y)))
for x in np.arange(233.4,284,.97):
    for y in np.arange(-324,-287,1.19):
        walking.append(abs(height(before,x,y)-height(after,x,y)))
edge=[]
for y,sign in ((-311,-1),(-265,1)):
    for x in np.arange(65.33,221,.37):
        z=zskin(x,y)+.05
        a=(x,y+sign*.15,z);v=(0,-sign,0)
        edge.append([before.ray_cast(a,v,.31)[0] is not None, after.ray_cast(a,v,.31)[0] is not None])
        if not edge[-1][1]:print('Opening',x,y,z)
counts=np.sum(edge,axis=0)
report=dict(walkingSamples=len(walking),maxTopChangeCm=max(walking),edgeSamples=len(edge),
            openBefore=int(len(edge)-counts[0]),openAfter=int(len(edge)-counts[1]))
print(report)
assert report['openAfter']==0 and report['maxTopChangeCm']<.005,report
(out/'checked-fbx.json').write_text(json.dumps(report,indent=2))
