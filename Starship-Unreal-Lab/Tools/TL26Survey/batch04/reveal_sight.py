"""Trace the actual light line in the closed-sill photographs through the native closed ship."""
import numpy as np
from PIL import Image

from reveal_revision import OUT, PRIOR, UP, read, write


def unit(v):
    return v/np.linalg.norm(v)


def ray_field(tri):
    a=tri[:,0]
    return a, tri[:,1]-a, tri[:,2]-a


def nearest(field,names,eye,direction):
    a,e1,e2=field
    pv=np.cross(direction,e2)
    det=np.einsum("ij,ij->i",e1,pv)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-9)
    s=eye-a
    u=np.einsum("ij,ij->i",s,pv)*inv
    q=np.cross(s,e1)
    v=(q@direction)*inv
    t=np.einsum("ij,ij->i",e2,q)*inv
    t[(np.abs(det)<1e-9)|(u<0)|(v<0)|(u+v>1)|(t<.01)]=np.inf
    i=int(np.argmin(t))
    return {"part":str(names[i]),"cm":float(t[i])} if np.isfinite(t[i]) else None


def run():
    sel=read(OUT/"selection.json")
    def triangles(m):
        return np.asarray(m["points"],float)[np.asarray(m["indices"]).reshape(-1,3)]
    native=read(OUT/"after/native-geometry.json")
    after={k:triangles(native[k]) for k in sel["after"]}
    old={UP:triangles(read(PRIOR/"after/native-geometry.json")[UP])}
    names=np.concatenate([np.full(len(t),k,dtype=object) for k,t in after.items()])
    new=ray_field(np.concatenate(list(after.values())))
    original=ray_field(np.concatenate([old[UP] if k==UP else t for k,t in after.items()]))
    data=read(OUT/"originals.json")
    results={}
    for height in (720,1080):
        row=data[f"{height}/sill_inside.png"]
        eye=np.array(row["after"]["eye"],float)
        front=unit(np.array(row["after"]["target"],float)-eye)
        right=unit(np.cross([0.,0.,1.],front))
        up=np.cross(front,right)
        gain=np.asarray(Image.open(row["after"]["path"]).convert("RGB"),dtype=int)-np.asarray(Image.open(row["before"]["path"]).convert("RGB"),dtype=int)
        h,w,_=gain.shape
        f=w/(2*np.tan(np.deg2rad(row["after"]["fov"])/2))
        checks=[]
        for x in np.linspace(w*.25,w*.75,15).astype(int):
            y0=int(h*(.30+.43*x/(w-1)))
            rad=int(h*.025)
            levels=gain[y0-rad:y0+rad+1,x].max(axis=1)
            y=y0-rad+int(levels.argmax())
            direction=unit(front+right*(x+.5-w/2)/f+up*(h/2-y-.5)/f)
            checks.append(dict(pixel=[int(x),y],rise=int(levels.max()),before=nearest(original,names,eye,direction),after=nearest(new,names,eye,direction)))
        results[str(height)]=checks
    write(OUT/"review"/"sill-rays.json",results)
    for key,vals in results.items():
        print(key,[(v["before"]["part"] if v["before"] else None,v["after"]["part"] if v["after"] else None,v["rise"]) for v in vals],flush=True)


if __name__=="__main__":
    run()
