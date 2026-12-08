"""Trace the inspection-port side of the cowl using the registered stern camera."""
import json
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineReturn873.return_scene import assembly as previous,site,prior
BASE='K01CowlBlend874'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name

def overlay(parts,case):
    root=HERE.parent/case/'model'
    for k,row in json.loads((root/'manifest.json').read_bytes())['parts'].items():
        parts[k]=site.fbx.batch_models(root/row['fbx'],{k})[k]

def assembled(after=False):
    parts,piv=previous()
    overlay(parts,BASE)
    if after:overlay(parts,HERE.name)
    return parts,piv

if __name__=='__main__':
    parts,piv=assembled()
    bvh,labels=site.make_tree(parts,piv)
    cam=site.measure.Camera('stern')
    for y in (562,575,585,595,600,610,620,630,639,646):
        for x in (888,904,920,930,938,946,954,964):
            p,n,i,_=bvh.ray_cast(cam.eye,cam.ray(x+.5,y+.5))
            if p:
                print(x,y,labels[i][:2], 'x y z',np.array(p).round(1),'v',round(p.y-p.z,1),'N',np.array(n).round(2))
