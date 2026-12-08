"""Measure the exported jamb and rail, then render the two matching assembly angles."""
from pathlib import Path
import sys
import json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01JambShoe889.model.build import BASE,KEY,OUT,TOOLS,actual_ring,assembly,find_group,prior,site
from K01HullJoints866 import clay


def main():
    rings=[]
    for case,root in [(BASE,131),(HERE.name,125)]:
        mesh,_,_=prior.load(case,KEY)
        f=np.array(mesh.faces);p=f[:,:,:3];g=prior.islands(p)
        beam=find_group(p,g,lambda lo,hi:abs(lo[0]-root)<.01 and hi[0]>900 and lo[1]>200 and hi[2]<90)
        post=find_group(p,g,lambda lo,hi:abs(hi[0]-156)<.2 and lo[0]<-170 and lo[1]>330 and hi[2]>300)
        rings.append(actual_ring(f,beam,217))
        if case==BASE:
            oldpost=p[post].reshape(-1,3)
            continue
        # Compare all vertices on the aperture side of the frame.
        def vertex_set(points):
            q=np.unique(np.round(points[points[:,0]<119],3),axis=0)
            return q
        assert np.array_equal(vertex_set(oldpost),vertex_set(p[post].reshape(-1,3)))
        jamb=prior.tree(f[post]);shoe=prior.tree(f[beam])
        def yspan(tree,x,z):
            front=tree.ray_cast((x,500,z),(0,-1,0),200)[0]
            back=tree.ray_cast((x,300,z),(0,1,0),200)[0]
            assert front and back,(x,z)
            return back.y,front.y
        joint=[]
        for x in (126.,130.,134.,138.,142.,146.,150.):
            for z in (12.,20.,29.,39.):
                A=yspan(jamb,x,z);B=yspan(shoe,x,z)
                # The visible post skin is a sheet. Measure the shoe's inboard
                # and outboard margins about that surface, not a solid-post volume.
                overlap=min(A[1]-B[0],B[1]-A[1])
                assert overlap>.1,(x,z,A,B)
                joint.append(overlap)
    assert np.allclose(*rings,atol=.002,rtol=0)
    result=dict(samples=len(joint),minMarginAroundPostSkinCm=min(joint),maxMarginAroundPostSkinCm=max(joint),unchangedOpeningBoundary=True,interfaceVertices=len(rings[1]))
    (OUT/'contact.json').write_text(json.dumps(result,indent=2))
    print(result,flush=True)
    parts,piv=assembly()
    parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    review=OUT/'review';review.mkdir(exist_ok=True)
    clay.main((parts,piv),review,solid=True,views=[
        ('after-side',(1.59,-3.61,.51),(.10,-1.,.18),2.55),
        ('after-oblique',(1.58,-3.59,.50),(-.55,-1.,.28),2.55)])
if __name__=='__main__':
    main()
