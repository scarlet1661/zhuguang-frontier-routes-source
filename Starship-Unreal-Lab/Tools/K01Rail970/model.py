"""Draw the door end of the cream rub rail into the adjoining ship skin."""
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
baseline = Path(read(ev / "K01Join969/selected-assets.json")["directory"])
row = read(baseline / "recipe.json")["rows"][k]
raw, tri, slots, groups = data(row["fbx"])
assert hashlib.sha256(Path(row["fbx"]).read_bytes()).hexdigest() == row["sha256"]
rail, frame, skin = 1315, 1311, 1281
xx, yy = skin_table(tri[groups == skin])

def shape(p):
    x, y, z = p.T
    w = smooth(-224., -193., x)
    x1 = x - 3.8 * w
    section = y - np.interp(x, xx, yy)
    return np.column_stack((x1, np.interp(x1, xx, yy) + section * (1. - .915*w),
                            3.3 + (z - 3.3) * (1. - .23*w)))

def protrusion(tris):
    points = tris.reshape(-1, 3)
    end = points[:, 0].max()
    points = points[points[:, 0] >= end-8.]
    return dict(endX=float(end), last8cmMaxProud=float((points[:,1]-np.interp(points[:,0],xx,yy)).max()))

def tree(tris):
    local = tris[tris[:,:,0].max(axis=1) > -226.]
    return BVHTree.FromPolygons(local.reshape(-1,3).tolist(), np.arange(local.size//3).reshape(-1,3).tolist(), all_triangles=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = io.read_surface(raw, 100, np.array(row["pivotCm"]))
faces = np.array(mesh.faces)
cc = islands(faces[:,:,:3])
assert len(faces) == len(tri) and np.count_nonzero(cc == rail) > 3000
ix = (cc == rail) & (faces[:,:,0].max(axis=1) > -224.)
p = faces[ix,:,:3].reshape(-1,3)
normals = faces[ix,:,3:6].reshape(-1,3)
jac = np.stack([(shape(p+d)-shape(p-d))/.002 for d in np.eye(3)*.001], axis=2)
faces[ix,:,3:6] = io.norm(np.linalg.solve(jac.transpose(0,2,1),normals[:,:,None])[:,:,0]).reshape(-1,3,3)
faces[ix,:,:3] = shape(p).reshape(-1,3,3)
mesh.faces = list(faces)
io.HERE = out / "model"
io.HERE.mkdir(parents=True,exist_ok=True)
io.ASSET = row["asset"].split("/Meshes/")[0]
io.ORIGINS[k] = np.array(row["pivotCm"])
built = io.register(k,mesh,row["slotAssets"],list(raw["UV"]),row["sha256"],{})
built_path = io.HERE / built["fbx"]
new_raw, new_t, new_slots, new_groups = data(built_path)
assert len(new_t)==len(tri) and np.array_equal(slots,new_slots)
assert np.array_equal(groups==rail,new_groups==rail)
unchanged = (groups!=rail) | (tri[:,:,0].max(axis=1)<=-224.)
# Export order is stable; winding is expressed in the FBX axis system.
max_shift = abs(np.sort(new_t[unchanged],axis=1)-np.sort(tri[unchanged],axis=1)).max()
assert max_shift < .002, max_shift
pairs = tree(new_t[new_groups==rail]).overlap(tree(new_t[new_groups==frame]))
assert not pairs, len(pairs)
before, after = protrusion(tri[groups==rail]), protrusion(new_t[new_groups==rail])
assert before["last8cmMaxProud"]>5 and 0 < after["last8cmMaxProud"] < 1.3
report = dict(before=before,after=after,frameRailOverlaps=len(pairs),unchangedTriangles=int(unchanged.sum()),
              unchangedMaximumCm=float(max_shift),source=row["sha256"],output=built["sha256"])
(out/"fit.json").write_text(json.dumps(report,indent=2))
(io.HERE/"manifest.json").write_text(json.dumps({"parts":{k:built}},indent=2))
print(report)

