from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlFillet879.frame_check import frame_faces,nearby,prior,BODY,tri_key
def ease(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)
OLD='K01CowlFillet879'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name

def split_groups():
    fixed,fs,_=prior.load('K01CowlCrown876',BODY)
    mesh,spec,uv=prior.load(OLD,BODY);f=np.asarray(mesh.faces)
    keys=set()
    for s in (1,-1):
        keys.update(tri_key(t[:,:3]) for t in frame_faces(fixed,fs,s))
    x,y,z=f[:,:,:3].transpose(2,0,1);y=abs(y)
    possible=(x.min(1)<-1139)&(x.max(1)<-1099)&(y.min(1)<269)&(y.max(1)>239)&(z.min(1)<281)&(z.max(1)>163)
    frames=np.array([i for i in np.flatnonzero(possible) if tri_key(f[i,:,:3]) in keys],int)
    of=np.asarray(fixed.faces)
    originals={tri_key(t[:,:3]) for t in of[nearby(of)]}
    hoods=np.array([i for i in np.flatnonzero(nearby(f)) if tri_key(f[i,:,:3]) not in originals],int)
    return f,np.array(mesh.slots),spec,uv,frames,hoods
