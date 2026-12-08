from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sill_scene import *
def setup():
    parts,piv=scene()
    skin,_=site.make_tree({k:v for k,v in parts.items() if k in ('part_01838','part_01839','part_02460','part_02461','part_02462','part_02463','part_02464','part_02465')},piv)
    mesh,row,uv=prior.load(BASE,KEY);F=np.asarray(mesh.faces);S=np.asarray(mesh.slots)
    mask=np.isin(S,[list(row['slotAssets']).index(k) for k in ('K01_PressFrame','K01_WindowSeal')])
    return mesh,row,uv,F,S,mask,prior.tree(F[mask]),skin
def depth(tree,x,z,k):
    h=tree.ray_cast((x,k*550,z),(0,-k,0),360)[0]
    return h.y*k if h else None
if __name__=='__main__':
    _,_,_,F,S,mask,tr,skin=setup()
    for x in range(818,936,3):
        ds=[]
        for z in np.arange(80.,175.,.5):
            a=depth(tr,x,z,1);b=depth(skin,x,z,1)
            if a is not None and b is not None and abs(a-b)<10 and b>a-.5:ds.append((z,b-a))
        if ds:print(x,np.round([min(v[0] for v in ds),max(v[0] for v in ds),max(v[1] for v in ds)],2).tolist())
    P=F[mask,:,:3].reshape(-1,3);P=P[(P[:,0]>855)&(P[:,0]<933)&(P[:,2]<154)&(P[:,1]>0)]
    print('frame vertices',np.round([P.min(0),P.max(0)],2))

