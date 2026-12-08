"""Turn in only the underside of the door-side end of the rubbing strake."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "K01Join969"))
from inspect_mesh import data, ev, islands, k, read
from build_mesh import io, skin_table, smooth

out = ev / here.name
base = Path(read(ev / "K01Rail970/selected-assets.json")["directory"])
row = read(base/"recipe.json")["rows"][k]
assert hashlib.sha256(Path(row["fbx"]).read_bytes()).hexdigest() == row["sha256"]
raw, tri, slots, groups = data(row["fbx"])
rail, frame, shell = 1315, 1311, 1281
xx, yy = skin_table(tri[groups==shell])

def turn(p):
    x, y, z = p.T
    weight = smooth(-238., -205., x) * (1. - smooth(-8., .1, z))
    skin = np.interp(x,xx,yy)
    result = p.copy()
    # Run out the thickness continuously; seat the concealed return behind
    # the wall instead of terminating the dark undercut on its outer face.
    result[:,1] -= weight * (.68 * (y - skin) + 1.35)
    return result

def triangle_tree(t):
    return BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = io.read_surface(raw,100,np.array(row["pivotCm"]))
f = np.array(mesh.faces)
cc = islands(f[:,:,:3])
mask = (cc==rail) & (f[:,:,0].max(1)>-238.) & (f[:,:,2].min(1)<.1)
p = f[mask,:,:3].reshape(-1,3)
n = f[mask,:,3:6].reshape(-1,3)
q = turn(p)
jac = np.stack([(turn(p+d)-turn(p-d))/.002 for d in np.eye(3)*.001],axis=2)
normal = io.norm(np.linalg.solve(jac.transpose(0,2,1),n[:,:,None])[:,:,0])
# The painted lower roll picks up the sidewall tangent as it meets it.
skin = np.interp(q[:,0],xx,yy)
slope = (np.interp(q[:,0]+.1,xx,yy)-np.interp(q[:,0]-.1,xx,yy))/.2
shell_normal = io.norm(np.column_stack((-slope,np.ones(len(q)),np.zeros(len(q)))))
blend = (.82*smooth(-232.,-206.,p[:,0])*(1-smooth(-6.,-.2,p[:,2]))
         *(1-smooth(.15,1.6,q[:,1]-skin))*smooth(.35,.82,(normal*shell_normal).sum(1)))
f[mask,:,3:6] = io.norm(normal*(1.-blend[:,None])+shell_normal*blend[:,None]).reshape(-1,3,3)
f[mask,:,:3] = q.reshape(-1,3,3)
mesh.faces = list(f)
io.HERE=out/"model"
io.HERE.mkdir(parents=True,exist_ok=True)
io.ASSET=row["asset"].split("/Meshes/")[0]
io.ORIGINS[k]=np.array(row["pivotCm"])
built = io.register(k,mesh,row["slotAssets"],list(raw["UV"]),row["sha256"],{})
_,new_t,new_slots,new_g = data(io.HERE/built["fbx"])
assert len(tri)==len(new_t) and np.array_equal(slots,new_slots)
assert np.array_equal(groups==rail,new_g==rail)
# Check all protected triangles, including the complete upper seam, by
# rereading the exported FBX. Sort triangle corners for FBX winding.
protected = (groups!=rail) | (tri[:,:,0].max(1)<=-238.) | (tri[:,:,2].min(1)>=.1)
assert np.array_equal(np.sort(tri[protected],axis=1),np.sort(new_t[protected],axis=1))
a=triangle_tree(new_t[(new_g==rail)&(new_t[:,:,0].max(1)>-239.)])
b=triangle_tree(new_t[(new_g==frame)&(new_t[:,:,0].max(1)>-239.)])
assert not a.overlap(b)
report = dict(unchangedTriangles=int(protected.sum()),triangles=len(tri),railFrameIntersections=0,
              source=row["sha256"],output=built["sha256"],protectedUpperZCm=.1)
(out/"fit.json").write_text(json.dumps(report,indent=2))
(io.HERE/"manifest.json").write_text(json.dumps({"parts":{k:built}},indent=2))
print(report)

