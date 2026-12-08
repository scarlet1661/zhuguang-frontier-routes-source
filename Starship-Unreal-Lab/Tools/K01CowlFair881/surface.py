"""Local tangent coordinates for the photographed inner white cowl joint, ship cm."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlCorner880.sections import prior,BODY,ease
BASE='K01CowlCorner880'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
ORIGIN=np.array([-1119.,300.,232.])
DIRECTION=prior.unit(np.array([-1.,.62,.69]))
RIGHT=prior.unit(np.cross([0.,0.,-1.],DIRECTION))
UP=prior.unit(np.cross(RIGHT,DIRECTION))
SCALE=278./800.
def project(points):
    q=(points-ORIGIN)
    return np.stack((400.+q@RIGHT/SCALE,239.-q@UP/SCALE,q@DIRECTION),axis=-1)
def world(u,v,h):
    return ORIGIN+(np.asarray(u)-400.)[...,None]*SCALE*RIGHT+(239.-np.asarray(v))[...,None]*SCALE*UP+np.asarray(h)[...,None]*DIRECTION
def sample(t,f,u,v):
    p,n,i,d=t.ray_cast(world(u,v,180.),-DIRECTION,360.)
    if p is None:raise ValueError(('miss',u,v))
    tri=f[i];p=np.asarray(p,dtype=float)
    bc=np.linalg.lstsq((tri[1:,:3]-tri[0,:3]).T,p-tri[0,:3],rcond=None)[0]
    row=tri[0]+bc@(tri[1:]-tri[0])
    row[:3]=p;row[3:6]=prior.unit(row[3:6])
    return row,int(i)
