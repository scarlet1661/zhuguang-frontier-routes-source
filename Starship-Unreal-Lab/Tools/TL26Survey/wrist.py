"""Locate actual forearm/sampling-tool surface crossings relative to the wrist pivot."""
from collections import defaultdict
import numpy as np
from common import OUT,read,write
from measure import source_parts,transform,ray
from plan import PROBE,arm,linkage

def run():
    src=read(OUT/"native-geometry.json")
    meshes={n:np.ascontiguousarray(np.array(v["points"])[np.array(v["indices"]).reshape(-1,3)]) for n,v in src.items()}
    _,labels=source_parts(meshes);fore,head=PROBE["movingParts"][-2:];rows=[]
    for name,r in PROBE["poses"].items():
        m=arm(r["angles"]);joint=linkage(r["angles"])[3][:3,3]
        a=transform(meshes[fore],m[fore]);b=transform(meshes[head],m[head]);contacts=defaultdict(list)
        for i,t in enumerate(a):
            low=t.min(0);high=t.max(0)
            for j in np.flatnonzero(((b.max(1)>=low-1e-6)&(b.min(1)<=high+1e-6)).all(1)):
                u=b[j]
                for trace,other in [(t,u),(u,t)]:
                    for v,w in zip(trace,np.roll(trace,-1,axis=0)):
                        e=w-v;length=np.linalg.norm(e)
                        if length<.0001:continue
                        for d in ray(other[None,...],v,e/length):
                            if d<=length+1e-4:contacts[(labels[fore][i],labels[head][j])].append(v+d*e/length)
        entries=[]
        for (p,q),vs in contacts.items():
            points=np.unique(np.round(vs,3),axis=0);i=np.argmax(np.linalg.norm(points-joint,axis=1))
            entries.append(dict(fore=p,head=q,points=len(points),maxDistanceFromWristCm=float(np.linalg.norm(points[i]-joint)),farthestCrossing=points[i].tolist()))
        rows.append(dict(pose=name,wrist=joint.tolist(),contacts=entries))
    write(OUT/"wrist.json",rows)
    for r in rows:print(r["pose"],[(v["fore"]+"/"+v["head"],round(v["maxDistanceFromWristCm"],1)) for v in r["contacts"]])
if __name__=="__main__":run()
