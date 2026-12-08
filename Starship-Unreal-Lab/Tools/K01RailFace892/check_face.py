"""Measure the cropped contact on the reloaded meshes and render the original two grey views."""
from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RailFace892.model.build import KEY,BASE,OUT,prior,rail_faces,jamb_group
from K01RailTurn891.check_turn import boundary,assembly,site,clay

def inspect(case):
    mesh,_,_=prior.load(case,KEY);f=np.asarray(mesh.faces)
    rail=rail_faces(f);post=jamb_group(f)
    beam,wall=prior.tree(f[rail]),prior.tree(f[post])
    def front(tree,x,z):
        hit,n,_,_=tree.ray_cast((x,500.,z),(0,-1,0),200)
        return np.array(hit),np.array(n)
    edge=[float(front(beam,125.01,z)[0][1]-front(wall,125.01,z)[0][1]) for z in (0.,7.,15.)]
    ns=[front(beam,x,12.)[1] for x in np.arange(125.5,146,1.)]
    diffs=np.degrees(np.arccos(np.clip(np.sum(np.array(ns[:-1])*ns[1:],axis=1),-1,1)))
    return dict(endProjectionBeyondJambCm=edge,peakFaceTurnPerCmDeg=float(diffs.max())),boundary(f[rail,:,:3])
def main():
    before,a=inspect(BASE);after,b=inspect(HERE.name)
    print(before,after,'open edges',len(a),len(b),'examples',list(set(a)^set(b))[:5],flush=True)
    assert a==b and max(after['endProjectionBeyondJambCm'])<0
    assert after['peakFaceTurnPerCmDeg']<before['peakFaceTurnPerCmDeg']
    (OUT/'section.json').write_text(json.dumps(dict(before=before,after=after,unpairedEdgeDelta=0),indent=2))
    print('section:',before,after,flush=True)
    parts,piv=assembly()
    parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    dest=OUT/'review';dest.mkdir(exist_ok=True)
    clay.main((parts,piv),dest,solid=True,views=[('after-side',(1.59,-3.61,.51),(.10,-1.,.18),2.55),
        ('after-oblique',(1.58,-3.59,.50),(-.55,-1.,.28),2.55)])
if __name__=='__main__':main()
