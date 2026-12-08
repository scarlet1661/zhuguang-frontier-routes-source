"""Blender background conversion and independent FBX import check."""
from pathlib import Path
import json

import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[2]/'Automation/Evidence/BridgeTreadArt'
layout=json.loads((root/'layout.json').read_bytes())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/layout['asset']))
mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
mesh.name='SM_MineBridge_TreadCassette'
dest=root/(mesh.name+'.fbx')
bpy.ops.export_scene.fbx(filepath=str(dest),object_types={'MESH'}, axis_forward='-Y',axis_up='Z',
                        apply_unit_scale=True,use_mesh_modifiers=False,add_leaf_bones=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(dest))
mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
mesh.data.calc_loop_triangles()
points=[mesh.matrix_world@v.co for v in mesh.data.vertices]
minima=[min(v[a] for v in points) for a in range(3)]
maxima=[max(v[a] for v in points) for a in range(3)]
assert max(abs(v-w) for v,w in zip(minima+maxima,[-.996,-.85,-.12,.996,.85,0]))<1e-5
slots=[m.name for m in mesh.data.materials]
count=len(mesh.data.loop_triangles)
assert slots==['Deck','Supports'] and count==layout['trianglesPerUnit'] and mesh.data.uv_layers
(root/'fbx-readback.json').write_text(json.dumps(dict(triangles=count,slots=slots,minMetres=minima,maxMetres=maxima,
    uvLayers=len(mesh.data.uv_layers),unrealVerified=False),indent=2))
print('FBX readback',count, slots, list(mesh.dimensions))
