"""Final FBX, photographed in neutral clay from the inspection camera and the reverse side."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842 import clay

OUT = clay.BASE / 'K01RoofTurret842R1/review/clay'
OLD = TOOLS / 'K01RoofTurret842/model'
NEW = HERE / 'model'
ARM = 'SM_K01Def_arm'
SOURCE_SHOT = clay.BASE / 'K01RoofTurret842/shipping/285c2fb26dc0/1080/captures.json'


def studio(scene):
    target = Vector((-3, 0, 4))
    for position, energy, size in [((-3, -4, 6), 690, 4), ((4, 2, 5), 750, 4), ((-3, 3, 1.5), 300, 2)]:
        light = bpy.data.lights.new('Clay area', 'AREA')
        light.energy, light.size = energy, size
        ob = bpy.data.objects.new('Clay area', light)
        scene.collection.objects.link(ob)
        ob.location = target + Vector(position)
        ob.rotation_euler = (target-ob.location).to_track_quat('-Z', 'Y').to_euler()
    scene.world = bpy.data.worlds.new('Grey workshop')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes['Background']
    background.inputs[0].default_value = (.16, .16, .16, 1)
    background.inputs[1].default_value = .65
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    camera = bpy.data.objects.new('Turret inspection', bpy.data.cameras.new('Inspection'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def align_inspection_camera(scene, camera, shot):
    numbers = lambda value: [float(x) for x in re.findall(r'[-+]?\d+\.?\d*', value)]
    loc = numbers(shot['camera'])
    pitch, yaw, roll = map(math.radians, numbers(shot['rotation']))
    assert abs(roll) < 1e-6
    camera.location = Vector((loc[0] / 100, -loc[1] / 100, loc[2] / 100))
    direction = Vector((math.cos(pitch)*math.cos(yaw), -math.cos(pitch)*math.sin(yaw), math.sin(pitch)))
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'PERSP'
    camera.data.sensor_fit = 'HORIZONTAL'
    camera.data.angle = math.radians(shot['fov'])
    settings = scene.render
    settings.resolution_x, settings.resolution_y = 1920, 1080
    settings.use_border = settings.use_crop_to_border = True
    # Pixel limits are exclusive at the right and bottom, as in the Shipping comparison.
    settings.border_min_x, settings.border_max_x = 70/1920, 720/1920
    settings.border_min_y, settings.border_max_y = 340/1080, 820/1080


def render(scene, name):
    scene.render.filepath = str(OUT / (name + '.png'))
    bpy.ops.render.render(write_still=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    camera = studio(scene)
    mat = clay.material('Satin grey clay', .32, .42)
    roof_mat = clay.material('Darker assembly context', .15, .65)
    original = clay.read(OLD / 'manifest.json')['parts']
    revised = clay.read(NEW / 'manifest.json')['parts']
    assert set(revised) == {ARM} and original[ARM]['sha256'] != revised[ARM]['sha256']
    spec = {**original, **revised}
    parts = [clay.add_fbx(name, NEW if name in revised else OLD, row, mat) for name, row in spec.items()]
    stock = clay.BASE / 'Turret250-20261030/native-run.json'
    barrel_path = Path(clay.read(stock)['evidence']) / 'reload-SM_K01Def_barrels_LOD0-render.json'
    barrel = clay.read(barrel_path)
    verts = (np.asarray(barrel['verticesCm']) + [-300, 0, 473]) * [.01, -.01, .01]
    tris = np.asarray(barrel['triangles']).reshape(-1, 3)
    normals = np.asarray(barrel['normals']) * [1., -1., 1.]
    parts.append(clay.add('SM_K01Def_barrels', verts, tris, mat, normals[tris]))
    roof_folder = TOOLS / 'K01Roof840r1/model'
    roof_row = clay.read(roof_folder / 'manifest.json')['parts']['part_02484']
    roof = clay.add_fbx('part_02484', roof_folder, roof_row, roof_mat)
    shot = next(row for row in clay.read(SOURCE_SHOT)['samples'] if row['file'] == 'roof-service.png')
    align_inspection_camera(scene, camera, shot)
    render(scene, '01-inspection')
    scene.render.use_border = scene.render.use_crop_to_border = False
    scene.render.resolution_x, scene.render.resolution_y = 960, 640
    camera.data.type = 'ORTHO'
    clay.camera_frame(camera, parts, (.38, 1., .45))
    render(scene, '02-reverse-cheek')
    arm = next(ob for ob in parts if ob.name == ARM)
    for ob in parts:
        ob.hide_render = ob != arm
    roof.hide_render = True
    clay.camera_frame(camera, [arm], (.38, 1., .45))
    render(scene, '03-reverse-arm-alone')
    (OUT/'sources.json').write_text(json.dumps(dict(
        rendering='CPU studio clay of final exported FBX; forward view uses source camera lens and crop',
        meshes={name: row['sha256'] for name, row in spec.items()},
        roof=roof_row['sha256'], barrelBuffer=hashlib.sha256(barrel_path.read_bytes()).hexdigest(),
        sourceCamera={key: shot[key] for key in ('camera','rotation','fov')},
        crop=[70,260,720,740]), indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
