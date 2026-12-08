"""Clay views of the two display skins, together and separated."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import clay as studio

r=studio.clay
studio.OUT=r.BASE/HERE.name/'review/clay'
studio.OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
cam=studio.studio(scene)
cam.data.type='ORTHO'
scene.view_settings.exposure=-.55
scene.render.resolution_x,scene.render.resolution_y=750,500
rows=r.read(HERE/'model/manifest.json')['parts']
pieces=[]
for key,level in [('SM_K01Def_base_T2',.19),('SM_K01Def_yaw',.43)]:
    pieces.append(r.add_fbx(key,HERE/'model',rows[key],r.material(key,level,.50)))
for name,eye,offset in [('overhead',(-.15,.03,1.),0.),('side',(-.46,-1.,.37),0.),
                        ('separated',(.46,-1.,.54),.35)]:
    pieces[1].location.z=offset
    r.camera_frame(cam,pieces,eye)
    cam.data.ortho_scale*=1.40 if offset else 1.12
    cam.location+=Vector((0.,0.,offset*.45))
    studio.render(scene,name)
