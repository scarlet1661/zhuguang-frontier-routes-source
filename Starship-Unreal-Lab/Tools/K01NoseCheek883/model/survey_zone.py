from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01CowlRoot878.scene import assembly,overlay,prior,site
KEY='SM_K01_ForwardShell829'
BASE='K01HullArcs867'
def scene():
    parts,piv=assembly(True)
    overlay(parts,'K01CowlSeam882')
    return parts,piv
if __name__=='__main__':
    mesh,r,uv=prior.load(BASE,KEY)
    p=np.asarray(mesh.faces)[:,:,:3]; s=np.array(mesh.slots); g=prior.islands(p)
    for i in np.unique(g):
        q=p[g==i].reshape(-1,3)
        if q[:,0].min()>655 and q[:,1].min()>0 and q[:,2].max()<202:
            print('island',len(q)//3, q.min(0).round(1), q.max(0).round(1),np.unique(s[g==i]))
    parts,piv=scene()
    tr,lab=site.make_tree(parts,piv)
    cam=site.measure.Camera('boarding')
    for y in (557,580,601,620,637,646,655,667,679):
        line=[]
        for x in range(1260,1556,3):
            h,n,i,d=tr.ray_cast(cam.eye,cam.ray(x,y))
            k=lab[i][:2] if h else ()
            if not line or line[-1][1]!=k:line.append((x,k,np.round(h,1).tolist() if h else ''))
        print('row',y,line)

