"""Measure re-opened UE LOD0 triangles; use author polygon membership only for naming witnesses."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import LAB, PACKAGE, read, write, data
from measure import native_function, transform
from plan import MECH, PROBE, arm, linkage, pose

OUT=LAB/"Automation/Evidence/TL26Batch02"
PREFIX="SM_TL26_"
distance=native_function()
G3=PACKAGE.parent/"candidate-b2-g3-exterior-works"

def native_meshes(part_names=None):
    native=read(OUT/"after/native-geometry.json")
    src=np.load(G3/"data/pieces.npz",allow_pickle=False)
    polygons=defaultdict(list)
    points_by_polygon=src["pts"]
    offset=0
    for name,label,n in zip(src["part"],src["piece"],src["n"],strict=True):
        n=int(n)
        if part_names is None or name in part_names:
            polygons[str(name)].append((str(label),points_by_polygon[offset:offset+n]))
        offset+=n
    src.close()
    labels={};triangles={};errors={}
    for name,mesh in native.items():
        if part_names is not None and name not in part_names:
            continue
        tri=np.asarray(mesh["points"],float)[np.asarray(mesh["indices"]).reshape(-1,3)]
        triangles[name]=np.ascontiguousarray(tri)
        ins=polygons[name]
        points,inds=np.unique(np.concatenate([p for _,p in ins]),axis=0,return_inverse=True)
        bypoint=defaultdict(set);count=0
        for index,(_,pts) in enumerate(ins):
            for key in inds[count:count+len(pts)]:bypoint[int(key)].add(index)
            count+=len(pts)
        points_ue,inv=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
        memberships=[];errors1=[];reverse=np.full(len(points),np.inf)
        for chunk in np.array_split(points_ue,max(1,(len(points_ue)+99)//100)):
            square=np.square(chunk[:,None,:]-points).sum(axis=2)
            errors1.extend(square.min(axis=1));reverse=np.minimum(reverse,square.min(axis=0))
            for distances in square:
                memberships.append(set().union(*(bypoint[int(i)] for i in np.flatnonzero(distances<.005**2))))
        err=float(np.sqrt(max(max(errors1),reverse.max())));assert err<.005,(name,err)
        errors[name]=err; labels[name]=[]
        for row in inv.reshape(-1,3):
            sets=[memberships[int(i)] for i in row];pool=set.intersection(*sets)
            choices={ins[i][0] for i in pool} if pool else set.intersection(*[{ins[i][0] for i in idx} for idx in sets])
            if len(choices)!=1:
                # Two identical triangles from two authored shells can share a boundary. Only use unambiguous witnesses.
                choices={'+'.join(sorted(choices)) or 'triangulated boundary'}
            labels[name].append(choices.pop())
        labels[name]=np.array(labels[name])
    write(OUT/"native-axis-errors.json",errors)
    return triangles,labels

class Scene:
    def __init__(self):
        self.parts,self.labels=native_meshes()
    def select(self,name,test):
        return np.ascontiguousarray(self.parts[name][[test(x) for x in self.labels[name]]])
    def obstacle(self,names,mats=None):
        mats=mats or {}; tris=[];labels=[]
        for name in names:
            t=self.parts[name]
            tris.append(transform(t,mats[name]) if name in mats else t)
            labels.extend(name.split(PREFIX)[-1]+'/'+s for s in self.labels[name])
        return np.ascontiguousarray(np.concatenate(tris)),np.asarray(labels)
    def moving_check(self,mech,fixed,labels):
        m=MECH[mech];name=m["movingParts"][0];mesh=self.parts[name]
        if m["kind"]=="slide":
            length=float(np.linalg.norm(m["slideUECm"]));steps=int(np.ceil(length))
        else:
            pivot=np.asarray(m["pivotUECm"])
            length=float(np.radians(abs(m["angleDeg"]))*np.linalg.norm(mesh-pivot,axis=-1).max())
            steps=int(abs(m["angleDeg"]))
        # Only triangles whose boxes can come near this part anywhere on the sweep can limit clearance.
        envelopes=np.concatenate([transform(mesh,pose(mech,t)[name]) for t in np.linspace(0,1,6)])
        low=envelopes.min(axis=(0,1))-length/10-5; high=envelopes.max(axis=(0,1))+length/10+5
        close=((fixed.max(axis=1)>=low)&(fixed.min(axis=1)<=high)).all(axis=1)
        fixed=np.ascontiguousarray(fixed[close]);labels=labels[close];assert len(fixed)
        @lru_cache(None)
        def point(t):
            d,i,j=distance(transform(mesh,pose(mech,t)[name]),fixed)
            return d,str(self.labels[name][i]),str(labels[j])
        times=np.linspace(0,1,steps+1); worst=min((point(float(t))[0],float(t)) for t in times)
        lower=float('inf')
        def certify(lo,hi,depth=0):
            nonlocal worst,lower
            mid=(lo+hi)*.5
            d=point(mid)[0];worst=min(worst,(d,mid))
            bound=d-length*(hi-lo)*.5
            if bound>1e-5 or d<1e-6 or depth>=12:
                lower=min(lower,bound);return
            certify(lo,mid,depth+1);certify(mid,hi,depth+1)
        for lo,hi in zip(times,times[1:]):certify(float(lo),float(hi))
        d,t=worst; result=dict(minimumCm=d,t=t,against=point(t)[2],movingFace=point(t)[1],
                  poses=point.cache_info().currsize,continuousLowerBoundCm=lower,
                  travelCm=length if m["kind"]=="slide" else None,angleDeg=m.get("angleDeg"))
        if d<1e-6:result["contactAtMinimum"]=True
        return result

