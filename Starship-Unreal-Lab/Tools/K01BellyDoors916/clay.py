"""Show both sides of the replacement leaves without the foreground struts."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from Exterior748.model import source
from K01ForeFootBay900 import section as studio
out=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
out.mkdir(exist_ok=True)
scene,cam=studio.s,studio.cam
scene.render.resolution_x,scene.render.resolution_y=800,440
scene.cycles.samples=12
scene.cycles.device='CPU'
clay=studio.material('Neutral cast grey',(.40,.414,.421))
doors={}
for sign,name in ((1,'DoorIn'),(-1,'DoorOut')):
    key='SM_K01_Box_'+name
    raw=source.batch_models(HERE/'model'/(key+'.fbx'),{key})[key]
    pts=(raw['V']*[100,-100,100])[raw['corners'][source.triangles(raw)]]
    doors[name]=pts+[561,180-sign*40.1,-60.72]
for k,t in doors.items():
    studio.draw(k,t,clay,[])
focus=Vector(studio.world([561,180,-61]))
for name,offset in [('outer',(.35,-.46,-1.)),('inner',(.48,-.65,1.))]:
    cam.location=focus+Vector(offset).normalized()*3
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=2.23
    scene.render.filepath=str(out/('clay-'+name+'.png'))
    bpy.ops.render.render(write_still=True)
