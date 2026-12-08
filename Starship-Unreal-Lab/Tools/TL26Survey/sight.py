"""Sight from the exact Shipping seat eye, using all opaque reopened triangles at the photographed pose."""
from collections import Counter
import numpy as np
from common import OUT,read,write,data
from plan import pose
from measure import ray,transform

def run():
    raw=read(OUT/"native-geometry.json")
    state={}
    for k,t in (("helm_seat",1),("probe","sample"),("port_cover",1)):state.update(pose(k,t))
    parts={}
    for k,r in raw.items():
        if k=="SM_TL26_Glass":continue
        tri=np.array(r["points"])[np.array(r["indices"]).reshape(-1,3)]
        parts[k]=transform(tri,state[k]) if k in state else tri
    spec=data("layout")["sight"];eye=np.array(spec["eye"])
    def trace(target,tolerance):
        delta=np.array(target)-eye;length=np.linalg.norm(delta);direction=delta/length
        hits=[]
        for name,tris in parts.items():
            ds=ray(tris,eye,direction);positive=ds[ds>.001]
            if len(positive):hits.append((float(positive[0]),name))
        if not hits:return dict(visible=True)
        d,n=min(hits)
        return dict(visible=bool(d>=length-tolerance),firstObject=n,hitDistanceCm=d,targetDistanceCm=float(length))
    zone=spec["zone"];grid=[]
    for dx in np.linspace(-zone["halfX"],zone["halfX"],9):
        for dy in np.linspace(-zone["halfY"],zone["halfY"],9):
            q=np.asarray(zone["centre"])+[dx,dy,0]
            grid.append(dict(point=q.tolist(),**trace(q,1)))
    write(OUT/"sight.json",dict(eye=eye.tolist(),zoneVisible=sum(g["visible"] for g in grid),zoneSamples=len(grid),
              blockers=dict(Counter(g["firstObject"] for g in grid if not g["visible"])),zone=grid,
              sampleTip=trace(spec["probeTipAtSample"],12),receivingMouth=trace(spec["portMouth"],12)))

if __name__=="__main__":run()
