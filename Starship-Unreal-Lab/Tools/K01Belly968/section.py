"""Connected shell pieces and cross sections used to fit the two sill ends."""
import numpy as np
from locate import g, inventory, read, orig, mesh

def islands(t):
    _,ix=np.unique(t.reshape(-1,3).round(2),axis=0,return_inverse=True)
    fa=ix.reshape(-1,3)
    # Iteratively propagate the minimum vertex label across triangle edges.
    labels=np.arange(ix.max()+1)
    while True:
        nxt=labels.copy()
        np.minimum.at(nxt,ix,np.repeat(labels[fa].min(1),3))
        nxt=nxt[nxt]
        if np.array_equal(nxt,labels):break
        labels=nxt
    return labels[fa[:,0]]

def load(key):
    _,r,d=inventory()[key]
    p=r["fbx"];raw=g.k1_fbx.batch_models(p,{key})[key]
    t,s=mesh(raw,r.get("pivotCm",r.get("pivot",orig.get(key,{}).get("origin",[0,0,0]))))
    return r,t,s,islands(t)

if __name__=="__main__":
    r,t,s,cc=load("part_02488")
    for i in [30649,31189,22507,30643,29542,29745,30255]:
        v=t[cc==cc[i]]
        print(i,"island",cc[i],len(v),v.min((0,1)).round(2),v.max((0,1)).round(2),np.unique(s[cc==cc[i]],return_counts=True))
    for lab in np.unique(cc[np.isin(np.arange(len(cc)),[30649,31189,22507,30643,29542,29745,30255])]):
        a=t[cc==lab].reshape(-1,3)
        print("end",lab,np.unique(a[(a[:,0]>-207)&(a[:,1]>360)&(a[:,2]<30)].round(1),axis=0)[::4].tolist()[:85])
