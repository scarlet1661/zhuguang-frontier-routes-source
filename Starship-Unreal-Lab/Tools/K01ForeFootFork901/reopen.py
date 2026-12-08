"""Check the saved Blender animation against the ship-space poses and door timing."""
from pathlib import Path
import sys,json,bpy,numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from model import OUT,pose
s=bpy.context.scene;basis=np.diag([1.,-1.,1.])
errors=[]
for f in (1,9,19,41,61,81):
    s.frame_set(f)
    for body,(r,p) in pose((f-1)/80).items():
        actual=np.array(bpy.data.objects[body].matrix_world)
        target=np.eye(4);target[:3,:3]=basis@r@basis
        target[:3,3]=basis@(p-[525,180,-95])*.01
        errors.append(np.abs(actual-target).max())
assert max(errors)<2e-5,max(errors)
print('REOPEN',len(errors),'body/frame checks, max component error',max(errors))
