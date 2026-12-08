"""Locate the exposed brow of the canopy by casting view rays against the glass and exterior trim."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import geometry

def parts():
    _,scene=geometry.scene()
    for k,r in json.loads((HERE/'model/manifest.json').read_bytes())['parts'].items():
        owner=k[-10:] if k.startswith('batch_') else k
        scene[owner]=geometry.native_tri(geometry.source.batch_models(HERE/'model'/r['fbx'],{k})[k],r['pivotCm'])
    return scene

def main():
    scene=parts()
    keys=list(scene)
    tris=[scene[k] for k in keys]
    tree=geometry.tre(tris)
    keys=np.repeat(keys,[len(v) for v in tris])
    e=Vector((1266.193,2310.751,515.188))
    pitch,yaw=np.deg2rad([-8.435337,-120.825222])
    f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    r=np.array([-np.sin(yaw),np.cos(yaw),0]);u=np.cross(f,r)
    for x in range(1339,1381,2):
        last=None;steps=[]
        for y in np.arange(493,530,.25):
            ray=Vector(f+(r*(x-960)+u*(540-y))*np.tan(np.deg2rad(38))/960).normalized()
            pt,normal,i,_=tree.ray_cast(e,ray,4000)
            k=keys[i] if i is not None else ''
            if k!=last and pt is not None:
                steps.append((round(y,1),k.replace('SM_K01_ForwardShell829','shell'),[round(v,1) for v in pt]))
            last=k
        print(x,steps)
if __name__=='__main__':main()
