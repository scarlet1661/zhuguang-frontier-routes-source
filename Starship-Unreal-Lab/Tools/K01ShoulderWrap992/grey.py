"""Show the finished installation and the actual return hidden under the tiles."""
from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
g=runpy.run_path(str(here.parent/'K01ShoulderKeeper991/grey.py'),init_globals={'evidence_name':here.name})
from K01ShoulderPump981.model import islands
import bpy
import numpy as np

a,b=g['fit']['kept'],g['fit']['capStart']
faces=g['faces'][a:b]
points=g['vertices']
components=islands(points[faces]*100)
indices=np.flatnonzero(components==components[0])
assert len(indices)>5000 and len(indices)<len(faces)
for part in g['parts']:
    part.hide_render=True
ids,tris=np.unique(faces[indices],return_inverse=True)
mesh=bpy.data.meshes.new('Continuous return')
mesh.from_pydata(points[ids].tolist(),[],tris.reshape(-1,3).tolist())
mesh.update()
mesh.normals_split_custom_set(g['raw']['N'].reshape(-1,3,3)[a+indices].reshape(-1,3).tolist())
for mat in g['parts'][1].data.materials:
    mesh.materials.append(mat)
mesh.polygons.foreach_set('material_index',g['raw']['mat'][a+indices].astype(np.int32))
obj=bpy.data.objects.new(mesh.name,mesh)
g['scene'].collection.objects.link(obj)
camera=g['camera']
camera.location=(2.8,-5.2,1.55)
g['aim'](camera,(1.15,.35,.23))
camera.data.ortho_scale=5.0
g['scene'].render.filepath=str(g['dest']/'grey-liner.png')
bpy.ops.render.render(write_still=True)
