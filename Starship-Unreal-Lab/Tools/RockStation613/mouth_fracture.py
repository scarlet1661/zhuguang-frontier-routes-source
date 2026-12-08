"""Cut one oblique fault across the exposed north lip; keep the loading benches intact."""
import json
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector


out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
base = out.parents[1] / 'Mouth620/bench'
spec = json.loads((base / 'blockout.json').read_bytes())
if (out/'geometry.json').exists():
    raise RuntimeError('Use a new study folder after producing a geometry receipt')
out.mkdir(parents=True, exist_ok=True)
# The old cross sections encode two concave caps. The exported, outward-facing
# triangles also give us exactly the surface which was mounted in the client.
vertices, triangles = [], []
for line in (base / 'NorthMouth.obj').read_text('ascii').splitlines():
    if line.startswith('v '):
        vertices.append(tuple(map(float, line.split()[1:])))
    elif line.startswith('f '):
        triangles.append(tuple(int(n)-1 for n in line.split()[1:]))
mesh = bpy.data.meshes.new('Previous lip in station metres')
mesh.from_pydata(vertices, [], triangles)
bm = bmesh.new()
bm.from_mesh(mesh)
# The same station-space plane cuts both the crest and the underside. Opposite
# sides of the fault remain joined by real rock at the back of the notch.
normal = Vector((.36, 1, .22))
levels = (91, 102, 110, 117, 127, 140, 154, 165)
for level in levels:
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces],
        plane_co=(245, level, 95), plane_no=normal.normalized(), dist=.00001)
original = {v: v.co.copy() for v in bm.verts}
for v, (x,y,z) in original.items():
    plane = y + .36*(x-245) + .22*(z-95)
    influence = np.interp(x, (170, 212, 263, 291), (0,1,1,0)) * np.interp(z,(60,76,95),(0,.74,1))
    recess = influence * np.interp(plane, levels, (0,1,5,30,32,16,5,0), left=0, right=0)
    drop = influence * np.interp(plane, levels, (0,1,3,18,22,12,4,0), left=0, right=0)
    v.co = (x-recess, y+.36*recess+.22*drop, z-drop)
assert all(v.co == co for v,co in original.items() if co.x<=170 or co.z<=60)
moved = [v for v,co in original.items() if (v.co-co).length > .001]
assert moved and max(original[v].z-v.co.z for v in moved)>18
# Remove only redundant cuts outside the displaced area, keeping hard edges.
flat = [e for e in bm.edges if e.is_manifold and all((v.co-original[v]).length < .0001 for v in e.verts)
        and e.calc_face_angle(0) < .00001]
if flat:
    bmesh.ops.dissolve_edges(bm, edges=flat, use_verts=False)
bmesh.ops.triangulate(bm, faces=list(bm.faces))
assert all(e.is_manifold for e in bm.edges)
bm.verts.index_update()
spec.update(vertices=[list(v.co) for v in bm.verts], faces=[[v.index for v in f.verts] for f in bm.faces])
assert min(f.calc_area() for f in bm.faces)>1e-8
spec['regions'] = ['brow' if f.calc_center_median().x>178 and f.calc_center_median().z>72
    else 'quarry' if f.calc_center_median().x<-88 else 'bank' for f in bm.faces]
bm.free()
spec.update(siteFile=str(base/'site.npz'),renderViews=['approach-far'],renderVariants=['after'])
(out/'blockout.json').write_text(json.dumps(spec,ensure_ascii=False),encoding='utf8')
