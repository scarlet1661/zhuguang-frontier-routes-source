"""Identify which surface produces the thin lower strip in the original camera."""
import json
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"K01Join969"))
from inspect_mesh import ev,data,k,eye,ray
out=ev/here.name
bounds=(402,423,474,439)
def visible_underlip(path):
    _,t,s,g=data(path)
    tree=BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
    face_count=0
    for x in range(bounds[0],bounds[2]):
        for y in range(bounds[1],bounds[3]):
            idx=tree.ray_cast(eye,ray((x+.5)/1.5-.5,(y+.5)/1.5-.5))[2]
            if idx is not None and g[idx]==1315 and s[idx]==4:
                face_count+=1
    return face_count
before=visible_underlip(ev/"K01Rail970/model"/(k+".fbx"))
after=visible_underlip(out/"model"/(k+".fbx"))
report=dict(camera="MAIN970 belly, 1080p",screenRect=bounds,beforeDarkReturnHits=before,afterDarkReturnHits=after)
(out/"underlip-rays.json").write_text(json.dumps(report,indent=2))
print(report)

