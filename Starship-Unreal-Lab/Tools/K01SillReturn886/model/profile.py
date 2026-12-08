from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene886 import *
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
import importlib.util
def nearest(points, queries):
    tr=KDTree(len(points))
    for i,p in enumerate(points):tr.insert(p,i)
    tr.balance()
    a=[tr.find(x) for x in queries.reshape(-1,3)]
    shape=queries.shape[:-1]
    return np.array([d for _,_,d in a]).reshape(shape),np.array([i for _,i,_ in a]).reshape(shape)
def sections(F,S):
    grid=np.load(TOOLS.parent/'Automation/Evidence/K01Rim864/review/sections.npz')['after']
    a,*_=prior.load('K01Rim864',KEY); b,*_=prior.load('K01Joints865',KEY)
    q=np.stack([grid[:27],grid[-1:-28:-1]])
    err,idx=nearest(np.asarray(a.faces)[:,:,:3].reshape(-1,3),q)
    assert err.max()<.002
    sp=importlib.util.spec_from_file_location('fit885',TOOLS/BASE/'model/build.py')
    mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
    pred=mod.refit(np.asarray(b.faces)[:,:,:3].reshape(-1,3)[idx].reshape(-1,3)).reshape(q.shape)
    mask=np.isin(S,[7,8])
    pos=F[mask,:,:3].reshape(-1,3)
    d,k=nearest(pos,pred);assert d.max()<.003,d.max()
    return pos[k]
def receiver(F,S):
    parts,piv=scene();del parts[KEY]
    keep={k:r for k,r in parts.items() if k in ['part_02460','part_02461','part_02462','part_02463','part_02464','part_02465','part_01838','part_01839','part_02484','part_01821','part_01822','part_01823']}
    tree,_=site.make_tree(keep,piv)
    skin=prior.tree(F[~np.isin(S,[7,8])])
    def height(p,n):
        hits=[t.ray_cast(p+55*n,-n,120)[0] for t in (tree,skin)]
        h=[float(np.dot(np.array(v)-p,n)) for v in hits if v is not None]
        return max(h) if h else None
    return height
if __name__=='__main__':
    _,_,_,F,S=data();grid=sections(F,S)[0];height=receiver(F,S)
    N=prior.unit(np.array([.42,.74,.53]));A=grid[14];D=(A-grid[18])/7.300
    for u in [0,6,12,18,22,26,30,34,38,42,46,50]:
        P=A+u*D
        print(u,[(j,round(h,1) if h is not None else None) for j in [0,3,5,6,7,8,9,12] for h in [height(P[j],N)]])
