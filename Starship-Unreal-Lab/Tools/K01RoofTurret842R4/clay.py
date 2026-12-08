"""Show the base in context, then the same exported skins on their own."""
from pathlib import Path
import sys
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842R1 import clay as studio

r = studio.clay
studio.OUT = r.BASE/HERE.name/'review/clay'
studio.OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
cam = studio.studio(scene)
grey = r.material('Cast grey', .34, .45)
base = [r.add_fbx(k,HERE/'model',v,grey) for k,v in r.read(HERE/'model/manifest.json')['parts'].items()]
prior = HERE.parent/'K01RoofTurret842R3/model'
parts = r.read(prior/'manifest.json')['parts']
supports = [r.add_fbx(k,prior,parts[k],grey) for k in ('SM_K01Def_arm','SM_K01Def_carrier')]
scene.render.resolution_x, scene.render.resolution_y = 900,650
cam.data.type = 'ORTHO'
for name, eye, assembled in [('assembly',(-.62,-1.,.61),True),
                             ('cover',(-.62,-1.,.61),False), ('reverse',(.55,.78,.65),False)]:
    for mesh in supports:
        mesh.hide_render = not assembled
    r.camera_frame(cam, base + (supports if assembled else []), eye)
    studio.render(scene, name)
