from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS/'K01SillClip885/model'))
import sill_scene as prev
from sill_scene import KEY,prior,site
BASE='K01SillClip885'
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
def scene():
    p,v=prev.scene()
    p[KEY]=site.fbx.batch_models(TOOLS/BASE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    return p,v
def data():
    mesh,row,uv=prior.load(BASE,KEY)
    return mesh,row,uv,np.asarray(mesh.faces),np.asarray(mesh.slots)
if __name__=='__main__':
    mesh,row,uv,F,S=data()
    mask=np.isin(S,[7,8])
    grp=prior.islands(F[mask,:,:3])
    for i in np.unique(grp):
        sel=grp==i
        pts=F[mask][sel,:,:3];lo=pts.min((0,1));hi=pts.max((0,1))
        if hi[0]>880 and hi[1]>250 and lo[2]<145:
            print('grp',i,len(pts),lo.round(1),hi.round(1))
    grid=np.load(TOOLS.parent/'Automation/Evidence/K01Rim864/review/sections.npz')['after']
    f864,*_=prior.load('K01Rim864',KEY);f865,*_=prior.load('K01Joints865',KEY)
    print('size',len(f864.faces),len(f865.faces))
    from mathutils.kdtree import KDTree
    class cKDTree:
        def __init__(self,pts):
            self.index=KDTree(len(pts))
            for i,p in enumerate(pts):self.index.insert(p,i)
            self.index.balance()
        def query(self,q):
            rows=[self.index.find(p) for p in q];return np.array([r[2] for r in rows]),np.array([r[1] for r in rows])
    f0=np.asarray(f864.faces)[:,:,:3].reshape(-1,3)
    f1=np.asarray(f865.faces)[:,:,:3].reshape(-1,3)
    d,idx=cKDTree(f0).query(grid[0])
    print('864 grid errors',d.round(3));p1=f1[idx];print('865',p1.round(2))
    import importlib.util
    sp=importlib.util.spec_from_file_location('old885',TOOLS/BASE/'model/build.py');b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b)
    q=b.refit(p1);dd,ix=cKDTree(F[mask,:,:3].reshape(-1,3)).query(q)
    print('885 reconstructed errors',dd.round(3));print('present',F[mask,:,:3].reshape(-1,3)[ix].round(2))
