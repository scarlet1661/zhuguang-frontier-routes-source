"""Show the MAIN840 roof lids both mounted and isolated, in the MAIN839 studio."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Roof839 import clay as studio
from K01Shoulder837.clay import fbx, geometry, load_overlay, tri_data

TARGET = HERE.parent/'K01Roof840r1' if '--r1' in sys.argv else HERE


def lid_meshes():
    rows,parts,pivots,_ = geometry()
    antenna = 'part_01908'
    if antenna not in parts:
        parts.update(fbx.batch_models(HERE.parents[1]/'SourceData/FBX'/rows[antenna]['fbx'],{antenna}))
    for previous in ('K01Nozzle832','K01Cowl835','K01Service838'):
        load_overlay(parts,pivots,HERE.parent/previous/'model')
    final = load_overlay(parts,pivots,TARGET/'model')
    assert list(final)==['part_02484']
    features = json.loads((TARGET/'model/geometry.json').read_bytes())['features']
    material = bpy.data.materials.new('Neutral grey metal')
    material.use_nodes = True
    principled = material.node_tree.nodes['Principled BSDF']
    principled.inputs['Base Color'].default_value = (.29,.29,.29,1)
    principled.inputs['Roughness'].default_value = .46
    for key,raw in parts.items():
        pivot = pivots.get(key,rows.get(key,{}).get('origin',[0,0,0]))
        pos = raw['V']+np.asarray(pivot)*[.01,-.01,.01]
        polys,corners = tri_data(raw)
        lid = np.zeros(len(polys),dtype=bool)
        if key in final:
            for name,block in features.items():
                if '08' in name:
                    start = block['firstTriangle']
                    lid[start:start+block['triangles']] = True
            assert lid.any()
        for select,isolated in [(lid,True),(~lid,False)]:
            if not select.any():
                continue
            mesh = bpy.data.meshes.new(key)
            mesh.from_pydata(pos.tolist(),[],polys[select].tolist())
            mesh.update()
            mesh.materials.append(material)
            if raw['N'] is not None:
                mesh.polygons.foreach_set('use_smooth',np.ones(select.sum(),dtype=bool))
                mesh.normals_split_custom_set(raw['N'][corners[select]].reshape(-1,3).tolist())
            obj = bpy.data.objects.new(key,mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj['updated'] = isolated
    return {key:row['sha256'] for key,row in final.items()}


if __name__=='__main__':
    studio.OUT = HERE.parents[1]/'Automation/Evidence'/TARGET.name/'review'
    studio.meshes = lid_meshes
    studio.main()
