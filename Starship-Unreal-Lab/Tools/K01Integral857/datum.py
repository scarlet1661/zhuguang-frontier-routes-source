"""Locate the selected A outline against the fixed shell, using the boarding camera."""
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Retainer855.model import build as prior
from K01Glazing856.model import build as prev
EYE=np.array((1266.193,2310.751,515.188))
pitch,yaw=np.deg2rad((-8.435337,-120.825222))
F=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
R=np.array([-np.sin(yaw),np.cos(yaw),0.])
U=np.cross(F,R)
K=960./np.tan(np.deg2rad(38))
def ray(uv):
    x,y=np.asarray(uv)*[290/660,225/512]+[1250,445]
    return prior.norm(F+(R*(x-960)+U*(540-y))/K)
def project(p):
    d=p-EYE
    return (np.stack((960+K*(d@R)/(d@F),540-K*(d@U)/(d@F)),axis=-1)-[1250,445])*[660/290,512/225]
if __name__=='__main__':
    from K01Recess854.visibility import overlay
    from K01Brow852 import lip
    scene=lip.parts();overlay(scene,prior.old.HERE)
    scene.pop(prior.KEY)
    old=prior.old
    _,shell,*_=old.old.context()
    old.remove_original_sills(shell);shell,_=old.pocket(shell)
    scene[prior.KEY]=np.asarray(shell.faces)[:,:,:3]
    tree=old.geom.tre(list(scene.values()))
    for pt in [(134,266),(135,193),(154,161),(220,130),(270,111),(315,96),(189,260),(187,201),(197,184),(233,167),(271,152),(304,139),(344,126),(350,410),(378,387),(365,403),(338,377)]:
        h,n,idx,_=tree.ray_cast(EYE,ray(pt),4000)
        name=None
        if idx is not None:
            for k,v in scene.items():
                if idx<len(v):
                    name=k;break
                idx-=len(v)
        print(pt,None if h is None else np.asarray(h).round(1),name)

