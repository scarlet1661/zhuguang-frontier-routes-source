"""Run in Blender. Export isolated body parts and sweep exactly the exported geometry."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFoot908 import assembly as a
from K01ForeFootYoke903 import check
g=a.build()
check.main(lambda:g,a.motion,a.OUT)
np.savez_compressed(a.OUT/'author.npz',**{key:value for k,(t,m) in g.items() for key,value in ((k,t),(k+'_slots',m))})
data={}
for i in range(201):
    pose=a.motion(i/200.)
    data[i]={k:dict(loc=v.tolist(),forward=r[:,0].tolist(),up=r[:,2].tolist()) for k,(r,v) in pose.items()}
(a.OUT/'expected-poses.json').write_text(json.dumps(data,separators=(',',':')))

