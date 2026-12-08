"""Associate fixed camera samples on both working decks with the actual native surface."""
from pathlib import Path
import json
import re
import sys

import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"fit"))
import door_glass_clearance as fit

ev=here.parents[2]/"Automation/Evidence/K01HelmIntegration"
fit.NATIVE=ev/"native-r18"
folder=ev/"craft-r18/r18/haven/1080"
samples=json.loads((folder/"phase-108.json").read_bytes())["presentationMetrics"]["samples"]
rays=[]
for name, windows in {
    "pilot-workspace-clean":[(25,400,590,1050),(1510,1910,570,1050),(1220,1320,730,1040)],
    "port-hand-clean":[(180,1690,320,875)],"starboard-hand-clean":[(200,1600,330,885)]
}.items():
    shot=next(s for s in samples if s["view"]==name)
    nums=lambda text:np.asarray([float(i) for i in re.findall(r'=([-+.\d]+)',text)])
    e=nums(shot["eye"])
    pitch,yaw,_=np.deg2rad(nums(shot["rotation"]))
    f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    up=np.cross(f,right)
    focal=960/np.tan(np.deg2rad(shot["fov"]*.5))
    for xmin,xmax,ymin,ymax in windows:
        for y in range(ymin,ymax,32):
            for x in range(xmin,xmax,32):
                direction=fit.unit(f+(x+.5-960)*right/focal+(540-y-.5)*up/focal)
                rays.append((name,x,y,e,direction))
eyes=np.stack([r[3] for r in rays]);directions=np.stack([r[4] for r in rays])
results=[None]*len(rays)
for row,tris in fit.candidate_triangles():
    with np.errstate(divide="ignore",invalid="ignore"):
        dist=(fit.bounds(tris)[:,None,:]-eyes)/directions
    low=np.minimum(*dist);high=np.maximum(*dist)
    indices=np.flatnonzero(np.maximum(0,low.max(1))<=high.min(1))
    if not len(indices):continue
    tree=fit.tree(tris)
    names=[m for m,_,count in row["primitiveRanges"] for _ in range(count)]
    for i in indices:
        p,n,idx,depth=tree.ray_cast(Vector(eyes[i]),Vector(directions[i]))
        if p is not None and (results[i] is None or results[i][0]>depth):
            results[i]=(round(depth,4),row["object"],names[idx])
out=ev/"craft-r19/inspection";out.mkdir(parents=True,exist_ok=True)
(out/"console-optical-samples.json").write_text(json.dumps([(*r[:3],*v) for r,v in zip(rays,results) if v]),encoding="utf8")
