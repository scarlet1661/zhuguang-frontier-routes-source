"""Render assembled and isolated coolant equipment from two real mesh views."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
from K01Shoulder837.clay import geometry, load_overlay, tri_data

OUT = TOOLS.parent/'Automation/Evidence/K01Service838/review'


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rows, meshes, pivots, _ = geometry()
    for name in ('K01Nozzle832', 'K01Cowl835', 'K01Service838'):
        parts = load_overlay(meshes, pivots, TOOLS/name/'model')
    clay = bpy.data.materials.new('Neutral inspection clay')
    clay.use_nodes = True
    shader = clay.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.31, .31, .31, 1.)
    shader.inputs['Roughness'].default_value = .42
    for key, raw in meshes.items():
        origin = pivots.get(key, rows.get(key, {}).get('origin', [0,0,0]))
        vertices = raw['V'] + np.asarray(origin)*[.01,-.01,.01]
        faces, corners = tri_data(raw)
        equipment = np.arange(len(faces)) < parts.get(key, {}).get('equipmentTriangles', 0)
        for select, changed in [(equipment, True), (~equipment, False)]:
            if not select.any():
                continue
            mesh = bpy.data.meshes.new(key)
            mesh.from_pydata(vertices.tolist(), [], faces[select].tolist())
            mesh.update()
            mesh.materials.append(clay)
            mesh.polygons.foreach_set('use_smooth', np.ones(select.sum(), dtype=bool))
            mesh.normals_split_custom_set(raw['N'][corners[select]].reshape(-1,3).tolist())
            obj = bpy.data.objects.new(key, mesh)
            scene.collection.objects.link(obj)
            obj['is_equipment'] = changed and key == 'part_02488'
    target = Vector((-7., -5.6, 1.07))
    for loc, power, size in [((-10,-14,10),4300,5), ((0,-13,4),1600,7), ((-11,-3,9),2000,5)]:
        light = bpy.data.lights.new('Softbox', 'AREA')
        light.energy, light.size = power, size
        obj = bpy.data.objects.new('Softbox', light)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (target-obj.location).to_track_quat('-Z','Y').to_euler()
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (.18,.18,.18,1)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value = .6
    camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 6.5
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', 8, True
    scene.render.resolution_x, scene.render.resolution_y = 1000, 520
    scene.render.resolution_percentage = 100
    scene.view_settings.exposure = -.7
    OUT.mkdir(parents=True, exist_ok=True)
    for name, vector in [('side', (.28,-1,.14)), ('rear', (-.7,-1,.36))]:
        camera.location = target + Vector(vector).normalized()*30
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        for isolated, state in [(False,'assembly'), (True,'parts')]:
            for obj in scene.objects:
                if obj.type == 'MESH':
                    obj.hide_render = isolated and not obj['is_equipment']
            scene.render.filepath = str(OUT/f'{name}-{state}.png')
            bpy.ops.render.render(write_still=True)
    (OUT/'clay.json').write_text(json.dumps({k:v['sha256'] for k,v in parts.items()},indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
