"""Hand the authored body triangles and native pose witnesses to FBX export."""
import sys,json,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from assembly import OUT,build,motion
OUT.mkdir(exist_ok=True,parents=True)
arrays={}
for k,(t,m) in build().items():
    arrays[k]=t;arrays[k+'_slots']=m
np.savez_compressed(OUT/'author.npz',**arrays)
samples={}
for n in range(201):
    row={}
    for k,(r,p) in motion(n/200).items():
        row[k]=dict(loc=p.tolist(),forward=r[:,0].tolist(),up=r[:,2].tolist())
    samples[n]=row
(OUT/'expected-poses.json').write_text(json.dumps(samples,separators=(',',':')))
