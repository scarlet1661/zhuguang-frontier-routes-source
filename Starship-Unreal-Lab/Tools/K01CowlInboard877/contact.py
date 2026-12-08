"""Confirm the final exported extension enters the fixed rear casing and clears the nozzle sleeve."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembly,prior,site,BODY,BASE,OUT,HERE
def tri_key(p):
    # FBX round-trips leave the original centimetre positions unchanged to 0.001 cm.
    return tuple(sorted(tuple(v) for v in np.round(p,3)))
def run():
    parts,piv=assembly()
    original=np.asarray(prior.load(BASE,BODY)[0].faces)[:,:,:3]
    final=np.asarray(prior.load(HERE.name,BODY)[0].faces)[:,:,:3]
    result={}
    for side,nozzle in [(1,'part_02476'),(-1,'part_02475')]:
        def region(p):
            y=side*p[:,:,1]
            return ((y.min(1)<315.2)&(y.max(1)>240.)&(p[:,:,2].min(1)>188.)&(p[:,:,2].max(1)<281.)
                    &(p[:,:,0].max(1)<-1089.)&(p[:,:,0].min(1)>-1172.))
        keys={tri_key(tr) for tr in original[region(original)]}
        new=np.array([tr for tr in final[region(final)] if tri_key(tr) not in keys])
        tree=prior.tree(new)
        p=original
        central=p[((side*p[:,:,1]).max(1)<314.9)&((side*p[:,:,1]).max(1)>185.)&(p[:,:,0].min(1)<-1070)&(p[:,:,0].max(1)>-1180)]
        sleeve,_=site.make_tree({nozzle:parts[nozzle]},piv)
        tail_intersections=tree.overlap(prior.tree(central))
        nozzle_intersections=tree.overlap(sleeve)
        assert tail_intersections and not nozzle_intersections,(side,len(tail_intersections),len(nozzle_intersections))
        result[str(side)]=dict(newInboardTriangles=len(new),centralCasingIntersectingTrianglePairs=len(tail_intersections),
                              nozzleSleeveIntersectingTrianglePairs=len(nozzle_intersections))
    (OUT/'root-contact.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':run()
