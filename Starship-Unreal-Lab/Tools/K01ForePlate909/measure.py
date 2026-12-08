"""Measure the disconnected plate itself, excluding the ankle, guides and pins."""
from pathlib import Path
import json
import numpy as np
from mathutils.bvhtree import BVHTree

out=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01ForePlate909'
data=np.load(out/'plate.npz');new=data['casting'];hardware=data['Shoe'][len(new):]
old=np.load(out.parent/'K01ForeFoot908/author.npz')['Shoe']
first=np.flatnonzero((old==hardware[0]).all((1,2))).item()
assert np.array_equal(old[first:first+len(hardware)],hardware)
old=np.concatenate([old[:first],old[first+len(hardware):]])
rows={}
for name,tris in [('before',old),('after',new)]:
    xyz=tris.reshape(-1,3)
    tree=BVHTree.FromPolygons(xyz.tolist(),np.arange(len(xyz)).reshape(-1,3).tolist(),all_triangles=True)
    widths={};heights=[]
    for x in np.arange(-47,47.25,.5):
        ys=[]
        for y in np.arange(139,220.25,.5):
            top=tree.ray_cast((x,y,1.),(0,0,-1),20.)[0]
            if top is None:continue
            lower=tree.ray_cast((x,y,-15.),(0,0,1),25.)[0]
            assert lower is not None
            heights.append(top.z-lower.z);ys.append(y)
        if x in (-40,40):widths[str(x)]=max(ys)-min(ys)
    rows[name]=dict(lengthCm=float(np.ptp(xyz[:,0])),widthAtXcm=widths,peakThicknessCm=float(np.ptp(xyz[:,2])),
                    meanVerticalThicknessCm=float(np.mean(heights)),planSampleStepCm=.5)
(out/'dimensions.json').write_text(json.dumps(rows,indent=2));print(rows)
