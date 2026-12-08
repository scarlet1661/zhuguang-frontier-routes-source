"""Locate the cream-to-belly silhouette and any exposed double edge, in the review camera."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"K01Join969"))
from inspect_mesh import data,ev,eye,ray,k

out=ev/here.name
def profile(fbx):
    _,t,s,c=data(fbx)
    tree=BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
    xs=np.arange(266,427,2)
    heights=[]
    doubles=[]
    for x in xs:
        boundary=None
        pale_below=False
        for y in np.arange(429,479,.5):
            idx=tree.ray_cast(eye,ray((x+.5)/1.5-.5,(y+.5)/1.5-.5))[2]
            cream=idx is not None and c[idx] in (1281,1315) and s[idx]==6
            if not cream and boundary is None:
                boundary=y
            if cream and boundary is not None and y>boundary+1.:
                pale_below=True
        heights.append(boundary)
        if pale_below:
            doubles.append(int(x))
    y=np.asarray(heights)
    near=y[(xs>=320)&(xs<=410)]
    return dict(x=xs.tolist(),y=y.tolist(),maxRise12px=float((near[:-6]-near[6:]).max()),splitColumns=doubles)

runs=[]
for folder in (ev/"K01Rail972",out):
    m=json.loads((folder/"model/manifest.json").read_bytes())["parts"][k]
    runs.append(profile(folder/"model"/m["fbx"]))
print([(r["maxRise12px"],r["splitColumns"],r["y"][::5]) for r in runs])
(out/"geometry-profile.json").write_text(json.dumps(dict(before=runs[0],after=runs[1]),indent=2))

