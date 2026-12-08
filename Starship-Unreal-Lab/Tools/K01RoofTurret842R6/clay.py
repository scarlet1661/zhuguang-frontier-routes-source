"""Studio views of the actual FBX meshes at two review poses."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import clay as studio

r=studio.clay
studio.OUT=r.BASE/HERE.name/'review/clay'
studio.OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
cam=studio.studio(scene)
mat=r.material('Neutral cast surfaces',.34,.46)
parts={}
for key,folder in [('arm',HERE),('carrier',HERE),('yaw',HERE.parent/'K01RoofTurret842R4')]:
    name='SM_K01Def_'+key
    row=r.read(folder/'model/manifest.json')['parts'][name]
    parts[key]=r.add_fbx(name,folder/'model',row,mat)
cam.data.type='ORTHO'
scene.render.resolution_x,scene.render.resolution_y=900,600
pivot=Vector((-3.,0.,4.73))
for name,pitch,eye,visible in [
        ('side-low',-6.,(-.42,1.,.30),('arm','carrier','yaw')),
        ('side-high',48.,(-.42,1.,.30),('arm','carrier','yaw')),
        ('return',20.,(-.86,.7,.75),('carrier',))]:
    parts['carrier'].matrix_world=Matrix.Translation(pivot) @ Matrix.Rotation(-math.radians(pitch),4,'Y') @ Matrix.Translation(-pivot)
    for key,ob in parts.items():
        ob.hide_render=key not in visible
    r.camera_frame(cam,[parts[k] for k in visible],eye)
    cam.data.ortho_scale *= 1.24 if name=='return' else 1.17
    cam.location.z += .06
    studio.render(scene,name)
