"""Photograph the final display meshes together from both sides."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import clay as studio

r=studio.clay
out=r.BASE/HERE.name/'review/clay'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
cam=studio.studio(scene)
grey=r.material('Neutral studio grey',.32,.42)
parts=r.read(HERE/'model/manifest.json')['parts']
objects=[r.add_fbx(k,HERE/'model',v,grey) for k,v in parts.items()]
samples=r.read(studio.SOURCE_SHOT)['samples']
studio.align_inspection_camera(scene,cam,next(x for x in samples if x['file']=='roof-service.png'))
studio.OUT=out
studio.render(scene,'roof')
scene.render.use_border=scene.render.use_crop_to_border=False
scene.render.resolution_x,scene.render.resolution_y=900,650
cam.data.type='ORTHO'
for name,eye in [('near',(-.55,-1,.42)),('reverse',(.35,1,.40))]:
    r.camera_frame(cam,objects,eye)
    studio.render(scene,name)
