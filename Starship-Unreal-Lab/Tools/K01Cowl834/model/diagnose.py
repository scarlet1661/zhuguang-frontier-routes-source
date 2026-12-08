"""Read actual model and material at a pixel of the low-angle close photo."""
import sys
import numpy as np
from mathutils import Vector
from pathlib import Path
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import survey
M=survey.measure
HERE=survey.HERE
def setup():
    rows,base=survey.scene()
    new=base.copy()
    spec=json.loads((HERE/'socket-rows.json').read_bytes())
    spec['parts']['part_02484']=json.loads((HERE/'hull-row.json').read_bytes())
    for k,s in spec['parts'].items():new[k]=M.prior.fbx.batch_models(HERE/s['fbx'])[k]
    eye=np.array([-1430.,1260.,37.])
    f=np.array([-1004.,608.,100.])-eye;f/=np.linalg.norm(f)
    r=np.cross([0,0,1],f);r/=np.linalg.norm(r);u=np.cross(f,r)
    fl=960./np.tan(np.radians(55./2.))
    trees=[M.tree(rows,parts) for parts in (base,new)]
    def ray(x,y,ix):
        tree=trees[ix]
        p,n,i,_=tree[0].ray_cast(Vector(eye),Vector(f+(x-960.)/fl*r-(y-540.)/fl*u))
        if i is None:return None
        return tree[1][i],p,n
    return ray
def main():
    ray=setup()
    points=[(819,229),(903,216),(927,265),(914,285),(960,281),(1096,194),(1054,802)]
    points+= [(x,y) for x,y in [(870,688),(882,692),(865,700),(873,700),(879,702),(886,702),(890,702),(897,704),(894,707),(971,700),(990,707)]]
    for xy in points:
        out=[]
        for i in (0,1):
            p=ray(*xy,i)
            out.append([p[0],np.array(p[1]).round(1).tolist()] if p else None)
        print(xy,out)
if __name__=='__main__':main()
