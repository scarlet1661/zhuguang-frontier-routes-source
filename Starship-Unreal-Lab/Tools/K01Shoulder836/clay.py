"""Two grey-model views of zones 03 and 04, each assembled and with the changed faces isolated."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
EV = TOOLS.parent / 'Automation/Evidence'
OUT = EV / 'K01Shoulder836/review'
sys.path.insert(0, str(EV / 'K01HullShellStudy/zone-plan-main831/multiview'))
from render_geometry import geometry, fbx, tri_data


def face_keys(mesh):
    triangles, _ = tri_data(mesh)
    points = np.rint(mesh['V'][triangles] * 100000).astype(np.int64)
    return [tuple(sorted(tuple(corner) for corner in tri)) for tri in points]


def main():
    rows, parts, pivots, _ = geometry()
    for folder in [TOOLS / n / 'model' for n in ('K01Nozzle832','K01Cowl835')]:
        for key, row in json.loads((folder / 'manifest.json').read_bytes())['parts'].items():
            path = folder / row['fbx']
            assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
            parts.update(fbx.batch_models(path, {key}))
            pivots[key] = row['pivot']
    manifest = json.loads((HERE / 'model/manifest.json').read_bytes())['parts']
    changed, hashes = {}, {}
    for key, row in manifest.items():
        old = set(face_keys(parts[key]))
        path = HERE / 'model' / row['fbx']
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        assert hashes[key] == row['sha256']
        parts.update(fbx.batch_models(path, {key}))
        changed[key] = np.array([ident not in old for ident in face_keys(parts[key])])
        assert 0 < changed[key].sum() < len(changed[key])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    materials = {}
    def clay(slot):
        value = (.11 if slot in ('K01_Plenum','K01_Graphite') else
                 .27 if slot in ('K01_SageFrame','K01_CastSlate') else .41)
        if value not in materials:
            mat = bpy.data.materials.new(f'Clay {value}')
            mat.use_nodes = True
            bs = mat.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Base Color'].default_value = (value,value,value,1)
            bs.inputs['Roughness'].default_value = .54
            materials[value] = mat
        return materials[value]
    for key, obj in parts.items():
        verts = obj['V'] + np.asarray(pivots.get(key,rows.get(key,{}).get('origin',[0,0,0]))) * [.01,-.01,.01]
        faces, corners = tri_data(obj)
        new = changed.get(key, np.zeros(len(faces), dtype=bool))
        slots = np.repeat(obj['mat'],obj['sizes']-2).astype(np.int32)
        for mask, isolated in ((new,True),(~new,False)):
            if not mask.any():
                continue
            mesh = bpy.data.meshes.new(key)
            mesh.from_pydata(verts.tolist(),[],faces[mask].tolist())
            mesh.update()
            for slot in obj['slots']:
                mesh.materials.append(clay(slot))
            mesh.polygons.foreach_set('material_index',slots[mask])
            if obj['N'] is not None:
                mesh.polygons.foreach_set('use_smooth',np.ones(mask.sum(),dtype=bool))
                mesh.normals_split_custom_set(obj['N'][corners[mask]].reshape(-1,3).tolist())
            piece = bpy.data.objects.new(key,mesh)
            scene.collection.objects.link(piece)
            piece['changed'] = isolated
    target = Vector((-6.0,-5.55,2.05))
    for loc,power,size in [((-8,-17,12),6500,9),((1,-9,12),3300,11),((-14,2,13),4600,9)]:
        lamp = bpy.data.lights.new('Studio','AREA')
        lamp.energy,lamp.size = power,size
        light = bpy.data.objects.new('Studio',lamp)
        scene.collection.objects.link(light)
        light.location = loc
        light.rotation_euler = (target-light.location).to_track_quat('-Z','Y').to_euler()
    scene.world = bpy.data.worlds.new('Grey')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.13,.14,.15,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .55
    camera = bpy.data.objects.new('Camera',bpy.data.cameras.new('Shoulder'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = 'ORTHO'
    scene.render.engine = 'CYCLES'
    scene.view_settings.exposure = -.65
    scene.cycles.device,scene.cycles.samples,scene.cycles.use_denoising = 'CPU',7,True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 1000,555,100
    OUT.mkdir(parents=True,exist_ok=True)
    for name, direction, width in [('side',(.26,-1,.19),11.0),('upper',(-.58,-1,.70),12.3)]:
        camera.location = target + Vector(direction).normalized()*35
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale = width
        for state, isolated in [('assembly',False),('changes',True)]:
            for piece in scene.objects:
                if piece.type == 'MESH':
                    piece.hide_render = isolated and not piece['changed']
            scene.render.filepath = str(OUT / f'clay-{name}-{state}.png')
            bpy.ops.render.render(write_still=True)
    (OUT/'clay.json').write_text(json.dumps(dict(sha256=hashes, changed={k:int(v.sum()) for k,v in changed.items()}),indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
