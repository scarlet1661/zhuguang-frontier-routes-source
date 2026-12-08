"""Identify the actual K-01 exterior surface under specific pixels in the 1080p Shipping frame."""
from collections import defaultdict
from pathlib import Path
import json
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
from model import source

eye=np.array([1266.192681,2310.751,515.187958])
p,y=np.radians([-8.435337,-120.825222])
forward=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)])
right=np.array([-np.sin(y),np.cos(y),0])
up=np.cross(forward,right)
focal=960/np.tan(np.radians(38.))
points={"black_line":(1052,560),"gold_line":(1065,573),"registration_main":(1072,525),
        "knuckle_upper":(1055,492),"knuckle_top":(1068,482),"knuckle_right":(1154,492),
        "plain_skin":(1159,536),"nose":(1513,664),"tail":(448,521),"headlight":(1537,653),
        "door_pillar":(847,544),"sleeve":(1341,600),"shoulder_skin":(783,550)}
rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
prior=LAB/"Tools/K01WholeShell829"
replacement={}
skip=set()
for family in ("shoulder","stern","forward"):
    m=json.loads((prior/family/"manifest.json").read_bytes())
    skip.update(m.get("hideVisualIds",[]))
    for key,spec in m["parts"].items():
        replacement[key]=prior/family/spec["fbx"]
assert len(replacement)==4
def pick():
    grouped=defaultdict(set)
    rays={}
    actors=defaultdict(list)
    for label,(sx,sy) in points.items():
        direc=forward+right*(sx+.5-960)/focal-up*(sy+.5-540)/focal
        rays[label]=direc
        for key,r in rows.items():
            if key in skip or r["kind"] not in ("visual","label"):continue
            lo=(np.array(r["boundsMin"])-eye-1)/direc
            hi=(np.array(r["boundsMax"])-eye+1)/direc
            if np.minimum(lo,hi).max()<=np.maximum(lo,hi).min() and np.maximum(lo,hi).min()>0:
                grouped[r["fbx"]].add(key)
    meshes={}
    for batch,ids in grouped.items():meshes.update(source.batch_models(LAB/"SourceData/FBX"/batch,ids))
    for key,path in replacement.items():meshes.update(source.batch_models(path,{key}))
    for key,m in meshes.items():
        v=m["V"]*[100,-100,100]+rows.get(key,{"origin":[0,0,0]})["origin"]
        corners=source.triangles(m)
        a,b,c=v[m["corners"][corners]].transpose(1,0,2)
        u=b-a; w=c-a; sides=np.repeat(m["mat"],m["sizes"]-2)
        for label,d in rays.items():
            h=np.cross(d,w); det=(h*u).sum(1)
            inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-8)
            s=eye-a; q=np.cross(s,u)
            beta=(s*h).sum(1)*inv; gamma=(q*d).sum(1)*inv; length=(w*q).sum(1)*inv
            good=np.flatnonzero((beta>=0)&(gamma>=0)&(beta+gamma<=1)&(length>0))
            if len(good):
                idx=good[np.argmin(length[good])]
                xyz=eye+d*length[idx]
                actors[label].append((round(float(length[idx]),2),key,m["slots"][sides[idx]],
                                      str(rows.get(key,{}).get("sourcePath","829 overlay")),xyz.round(1).tolist()))
    for label,found in actors.items():print(label,sorted(found)[:2])

if __name__=="__main__":pick()
