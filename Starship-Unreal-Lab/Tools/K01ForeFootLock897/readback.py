"""Read the saved Blender action without invoking the authoring or pose functions."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector

out=Path(bpy.data.filepath).parent
scene=bpy.context.scene
bolt=bpy.data.objects['Downlock shear pin']
rubber=bpy.data.objects['Original sole rubber']
link=bpy.data.objects['Motion / arm-459']
door=bpy.data.objects['part_02206']
def bounds(ob):
    pts=np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
    return pts.min(0),pts.max(0)
def read(f):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    return np.array([-100*bounds(bolt)[1][1],100*bounds(rubber)[0][2],
                     np.degrees(link.rotation_euler.y),door.location.y*100])
seq=np.array([read(f) for f in range(1,82)])
rel=seq-seq[0]
assert np.max(np.abs(seq-seq[::-1]))<.001
assert np.max(np.abs(rel[:13,1:3]))<.001
assert abs(rel[10,0]-14.3)<.001
assert np.min(rel[10:41,0])>14.299
assert np.min(np.diff(rel[:41,1]))>-.001
assert abs(rel[40,1]-37.9732)<.005 and abs(rel[40,2])>50
assert abs(rel[40,3])>90
assert np.max(np.abs(rel[68:,1:3]))<.001 and abs(rel[68,0]-14.3)<.001
r=dict(frames=81,sceneFps=scene.render.fps,lockedToReleasedCm=round(float(rel[10,0]),3),
       deployedBeforeRelatch=True,restoredPoseMaxError=float(np.max(abs(rel[-1]))),
       sameOnReturnMaxError=float(np.max(np.abs(seq-seq[::-1]))))
(out/'animation-readback.json').write_text(json.dumps(r,indent=2))
print('REOPEN',r)
