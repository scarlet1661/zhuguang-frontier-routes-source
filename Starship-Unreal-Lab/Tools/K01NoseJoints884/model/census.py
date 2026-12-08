import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sections import *
def signature(tri):return tuple(sorted(tuple(q) for q in np.round(tri[:,:3],2)))
def retained(F,S):
    orig,*_=prior.load('K01HullArcs867',KEY)
    keys={(int(slot),signature(tri)) for slot,tri in zip(orig.slots,orig.faces)}
    return np.array([(int(s),signature(f)) in keys for f,s in zip(F,S)])
if __name__=='__main__':
    m,row,uv=prior.load(BASE,KEY);F=np.array(m.faces);S=np.array(m.slots);keep=retained(F,S)
    print('kept',keep.sum(),len(F),np.sum(~keep[:26452]),np.sum(keep[26452:]))
    groups=prior.islands(F[keep,:,:3])
    for g in np.unique(groups):
        q=F[keep][groups==g,:,:3].reshape(-1,3);l,u=q.min(0),q.max(0)
        if l[0]<700 and u[0]>790 and u[2]<110 and u[2]>0:print('base island',len(q)//3,l.round(1),u.round(1),np.unique(S[keep][groups==g]))

