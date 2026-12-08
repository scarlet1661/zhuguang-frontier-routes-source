"""Photograph the exported cosmetic mesh, with and without surrounding parts."""
from pathlib import Path
import sys
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import clay as studio

r = studio.clay
studio.OUT = r.BASE/HERE.name/'review/clay'
studio.OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
cam = studio.studio(scene)
mat = r.material('Neutral grey',.34,.46)
objects = {}
for revision, names in [(HERE,['SM_K01Def_arm']),
                        (HERE.parent/'K01RoofTurret842R3',['SM_K01Def_carrier']),
                        (HERE.parent/'K01RoofTurret842R4',['SM_K01Def_yaw','SM_K01Def_base_T2'])]:
    parts = r.read(revision/'model/manifest.json')['parts']
    for key in names:
        objects[key]=r.add_fbx(key,revision/'model',parts[key],mat)
scene.render.resolution_x,scene.render.resolution_y=900,650
cam.data.type='ORTHO'
for name,eye,full in [('mounted',(-.55,-1.,.42),True),('arm',(-.55,-1.,.42),False),
                      ('reverse',(.42,1.,.37),False)]:
    for key,ob in objects.items():
        ob.hide_render = not full and key!='SM_K01Def_arm'
    r.camera_frame(cam,[p for p in objects.values() if not p.hide_render],eye)
    studio.render(scene,name)
