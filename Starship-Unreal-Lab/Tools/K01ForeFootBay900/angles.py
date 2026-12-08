"""Three new review cameras for the actual MAIN900 export. No mesh edits."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import section as scene

dest=scene.REV/'angles'
dest.mkdir(exist_ok=True)
meshes=dict(np.load(scene.OUT/'groups.npz'))
hull=scene.surroundings()['part_02484']
scene.s.render.resolution_x=1280
scene.s.render.resolution_y=800
scene.s.cycles.samples=32
scene.s.cycles.device='CPU'
scene.s.world.node_tree.nodes['Background'].inputs[0].default_value=(.38,.43,.45,1)
scene.light('Under-belly bounce',(1.4,-2.0,-2.0),115,2.2)

def photograph(name,land,target,eye,width,hull_crop=None,isolated=False):
    if (dest/(name+'.png')).is_file():
        return
    objects=[]
    if hull_crop:
        ob=scene.draw('Local belly',hull,scene.shell,hull_crop)
        if ob:objects.append(ob)
    mats={'Mount':scene.mount,'Shoe':scene.sole,'DoorIn':scene.door,'DoorOut':scene.door}
    poses=scene.motion(land)
    for key,t in meshes.items():
        if isolated and key.startswith('Door'):continue
        material=mats[key] if key in mats else (scene.silver if int(key[-1])%2 else scene.grey)
        r,p=poses[key]
        objects.append(scene.draw(key,t@r.T+p,material,[]))
    aim=Vector(scene.world(target))
    cam=scene.cam
    cam.location=aim+Vector(eye).normalized()*4
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    scene.s.render.filepath=str(dest/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    for ob in objects:
        bpy.data.objects.remove(ob,do_unlink=True)

# The same camera in both frames makes the area masked by the open doors legible.
cam=([505,180,-107],(-1.0,-.76,.15),2.62)
crop=[(0,379,1),(0,628,-1),(1,124,1),(1,236,-1),(2,-85,1),(2,-36,-1)]
photograph('rear-oblique-mounted',1.,*cam,hull_crop=crop)
photograph('rear-oblique-exposed',1.,*cam,isolated=True)
photograph('shoe-yokes',1.,[448,180,-150],(-.84,-.42,.68),1.18,isolated=True)
# Remove only the top of the well and its near side. Both doors and all
# mechanical components remain intact in the stowed pose.
cut=[(0,506,1),(0,616,-1),(1,134,1),(1,224,-1),(2,-64,1),(2,-47,-1)]
photograph('stowed-from-above',0.,[560,179,-53],(-.62,-.73,1.50),1.72,hull_crop=cut)
