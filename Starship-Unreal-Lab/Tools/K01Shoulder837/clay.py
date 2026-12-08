"""Render the shoulder pressing and its mounted context in two raking studio views."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
EVIDENCE = TOOLS.parent / 'Automation/Evidence'
OUT = EVIDENCE / 'K01Shoulder837/review'
sys.path.insert(0, str(TOOLS))
from K01Shoulder836.clay import face_keys, geometry, fbx, tri_data


def load_overlay(meshes, pivots, folder):
    manifest = json.loads((folder / 'manifest.json').read_bytes())['parts']
    for key, row in manifest.items():
        path = folder / row['fbx']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
        meshes.update(fbx.batch_models(path, {key}))
        pivots[key] = row['pivot']
    return manifest


def add_geometry():
    rows, meshes, pivots, _ = geometry()
    for name in ('K01Nozzle832', 'K01Cowl835', 'K01Shoulder836'):
        base = load_overlay(meshes, pivots, TOOLS / name / 'model')
    previous = {key: set(face_keys(meshes[key])) for key in base}
    current = load_overlay(meshes, pivots, HERE / 'model')
    for key, source in meshes.items():
        origin = pivots.get(key, rows.get(key, {}).get('origin', [0, 0, 0]))
        vertices = source['V'] + np.asarray(origin) * [.01, -.01, .01]
        polys, corners = tri_data(source)
        changed = np.zeros(len(polys), dtype=bool)
        if key in current:
            changed = np.array([face not in previous[key] for face in face_keys(source)])
            assert changed.any()
        for isolated, mask in ((True, changed), (False, ~changed)):
            if not mask.any():
                continue
            mesh = bpy.data.meshes.new(key)
            mesh.from_pydata(vertices.tolist(), [], polys[mask].tolist())
            mesh.update()
            if source['N'] is not None:
                mesh.polygons.foreach_set('use_smooth', np.ones(mask.sum(), dtype=bool))
                mesh.normals_split_custom_set(source['N'][corners[mask]].reshape(-1, 3).tolist())
            obj = bpy.data.objects.new(key, mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj['new_geometry'] = isolated
            obj['visible_shoulder'] = key == 'part_02488'
    return {key: row['sha256'] for key, row in current.items()}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hashes = add_geometry()
    scene = bpy.context.scene
    target = Vector((-5.52, -4.48, 2.14))
    studio = bpy.data.materials.new('Neutral machined clay')
    studio.use_nodes = True
    bsdf = studio.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.32, .32, .32, 1)
    bsdf.inputs['Roughness'].default_value = .37
    for obj in scene.objects:
        obj.data.materials.append(studio)
    for loc, power, size in [((-6,-12,13),4200,7), ((3,-10,5),1500,6), ((-12,2,10),2900,7)]:
        light = bpy.data.lights.new('Softbox', 'AREA')
        light.energy, light.size = power, size
        obj = bpy.data.objects.new('Softbox', light)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (target - obj.location).to_track_quat('-Z','Y').to_euler()
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.13, .14, .15, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .55
    camera = bpy.data.objects.new('Shoulder', bpy.data.cameras.new('Shoulder'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = 'ORTHO'
    scene.render.engine = 'CYCLES'
    scene.view_settings.exposure = -.8
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', 8, True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1040, 580, 100
    OUT.mkdir(parents=True, exist_ok=True)
    for name, direction, width in [('side', (.32,-1,.28), 10.7), ('upper', (-.4,-1,.86), 11.2)]:
        camera.location = target + Vector(direction).normalized() * 35
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale = width
        for isolated, state in ((False,'assembly'), (True,'changed')):
            for obj in scene.objects:
                if obj.type == 'MESH':
                    obj.hide_render = isolated and not (obj['new_geometry'] and obj['visible_shoulder'])
            scene.render.filepath = str(OUT / f'{name}-{state}.png')
            bpy.ops.render.render(write_still=True)
    (OUT/'clay.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
