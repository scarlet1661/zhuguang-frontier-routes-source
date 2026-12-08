"""Identify the visible joint and its component boundaries in the mounted mesh."""
from pathlib import Path
import sys,numpy as np
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/"K01Belly968"),str(here.parent)]
from locate import g,ev,read,mesh,hits,eye,ray
from section import islands
base=Path(read(ev/"K01Belly968/selected-assets.json")["directory"])
k="part_02488"
row=read(base/"recipe.json")["rows"][k]
def data(path):
    raw=g.k1_fbx.batch_models(path,{k})[k]
    t,slots=mesh(raw,row["pivotCm"])
    cc=islands(t)
    return raw,t,slots,cc
def inspect():
    raw,t,s,cc=data(row["fbx"])
    px=[(194,412),(315,398),(325,405),(336,407),(307,415),(382,392),(450,372),(507,355),
        (240,486),(266,516),(277,507),(330,475),(350,454),(366,447),(401,432),(361,466),(380,455)]
    for xy,(ids,d) in zip(px,hits(t,[ray((x+.5)/1.5-.5,(y+.5)/1.5-.5) for x,y in px])):
        if len(ids):
            j=ids[np.argmin(d[ids])];p=eye+d[j]*ray((xy[0]+.5)/1.5-.5,(xy[1]+.5)/1.5-.5)
            print(xy,"group/slot",cc[j],s[j],p.round(1))
    for l in np.unique(cc):
        q=t[cc==l]
        if q.max((0,1))[0]>-265 and q.min((0,1))[0]<-230 and q.min((0,1))[2]<10 and q.max((0,1))[1]>385:
            print("piece",l,len(q),q.min((0,1)).round(1),q.max((0,1)).round(1))
if __name__=="__main__":inspect()
