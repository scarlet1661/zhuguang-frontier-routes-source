"""Detect a second visible cream strip below the dark rail in the cropped view."""
from pathlib import Path
import json,sys
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"K01Join969"))
from inspect_mesh import data,ev,eye,ray,k

def cutbacks(path):
    _,t,s,c=data(path)
    tree=BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
    columns=[]
    for x in range(246,415):
        last_dark=None
        for y in range(418,484):
            idx=tree.ray_cast(eye,ray((x+.5)/1.5-.5,(y+.5)/1.5-.5))[2]
            if idx is None:
                continue
            if c[idx]==1315 and s[idx]==4:
                last_dark=y
            if c[idx]==1281 and s[idx]==6 and last_dark is not None and y>=last_dark+2:
                columns.append(x)
                break
    return columns
out=ev/here.name
before=cutbacks(ev/"K01Rail971/model"/(k+".fbx"))
row=json.loads((out/"model/manifest.json").read_bytes())["parts"][k]
after=cutbacks(out/"model"/row["fbx"])
print("double-edge columns:",(len(before),before[:3],before[-3:]),(len(after),after[:3],after[-3:]))
(out/"contour.json").write_text(json.dumps(dict(before=before,after=after),indent=2))

