"""Trace the disputed sill pixels through the MAIN967 mounted geometry."""
import sys,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"K01Belly966"))
import geometry as g
lab=g.lab;ev=g.out.parent;out=ev/here.name
read=g.read
orig={r["id"]:r for r in read(lab/"SourceData/import-manifest.json")["parts"]}
base=Path(read(ev/"K01Belly967/selected-assets.json")["directory"])
def inventory():
    selected=read(base/"mounted/files.json")
    result={}
    for p in ev.glob("K01*/assets/*/recipe.json"):
        b=p.parent/"bundle/files.json"
        if not b.is_file():continue
        rank=next((len(k)-len(k.lstrip("z")) for k,v in read(b).items()
                   if k.endswith(".ucas") and selected.get(k)==v),None)
        if rank is None:continue
        j=read(p);rows=j.get("rows",{}).copy()
        if isinstance(j.get("fbx"),str):
            name=Path(j["fbx"]).stem
            rows[name]=dict(j.get("expected",{}),fbx=j["fbx"],sha256=j.get("sha256"))
        for k,r in rows.items():
            if not isinstance(r,dict) or not r.get("fbx"):continue
            key=k[k.index("part_"):] if k.startswith("batch_") else k
            if key not in result or rank>result[key][0]:result[key]=(rank,r,p.parent)
    return result
eye=np.array([265.,744.,-149.]);ahead=np.array([0.,350.,-62.])-eye
ahead/=np.linalg.norm(ahead);right=np.cross([0,0,1],ahead);right/=np.linalg.norm(right)
up=np.cross(ahead,right)
def ray(x,y):
    d=ahead+(x+.5-640)/1108.5125*right+(360-y-.5)/1108.5125*up
    return d/np.linalg.norm(d)
def bounds_hit(lo,hi,dirs):
    t1=(lo-eye)/dirs;t2=(hi-eye)/dirs
    return (np.maximum(np.minimum(t1,t2).max(1),5)<np.minimum(np.maximum(t1,t2).min(1),1000)).any()
def hits(tri,dirs):
    a,b,c=tri.transpose(1,0,2);e1=b-a;e2=c-a;diff=eye-a;q=np.cross(diff,e1)
    for d in dirs:
        h=np.cross(d,e2);det=(e1*h).sum(1);ok=abs(det)>1e-8
        inv=1/np.where(ok,det,1.);u=(diff*h).sum(1)*inv;v=(q@d)*inv;t=(e2*q).sum(1)*inv
        yield np.flatnonzero(ok&(u>=0)&(v>=0)&(u+v<=1)&(t>5)&(t<1000)),t
def mesh(raw,pivot):
    f=g.k1_fbx.triangles(raw)
    t=(raw["V"]*[100,-100,100]+pivot)[raw["corners"][f]]
    return t,np.repeat(raw["mat"],raw["sizes"]-2)
if __name__=="__main__":
    px=[(220,270),(305,279),(304,250),(289,312),(338,276),(353,279),(377,279),(402,277),(435,276),(515,270),(475,256)]
    dirs=np.array([ray(*xy) for xy in px]);hist=[[] for _ in px]; inv=inventory()
    todo={}
    for k in set(orig)|set(inv):
        r=orig.get(k,{})
        if k in inv:
            _,row,_=inv[k];file=Path(row["fbx"])
            if not file.is_file():continue
            pivot=row.get("pivotCm",row.get("pivot",r.get("origin",[0,0,0])))
            bbox=row.get("boundsLocalCm")
            if bbox is not None and not bounds_hit(np.asarray(bbox[0])+pivot,np.asarray(bbox[1])+pivot,dirs):continue
            todo.setdefault(file,[]).append((k,file.stem,pivot))
        elif bounds_hit(np.asarray(r["boundsMin"]),np.asarray(r["boundsMax"]),dirs):
            todo.setdefault(lab/"SourceData/FBX"/r["fbx"],[]).append((k,k,r["origin"]))
    for path,items in todo.items():
        raw=g.k1_fbx.batch_models(path,{name for _,name,_ in items})
        for k,name,pivot in items:
            if name not in raw:continue
            t,slots=mesh(raw[name],pivot)
            for i,(ids,dist) in enumerate(hits(t,dirs)):
                if len(ids):
                    j=ids[np.argmin(dist[ids])]
                    hist[i].append((round(dist[j],2),k,int(j),int(slots[j]),(eye+dirs[i]*dist[j]).round(1).tolist()))
    for xy,h in zip(px,hist):
        print(xy,sorted(h)[:6])
