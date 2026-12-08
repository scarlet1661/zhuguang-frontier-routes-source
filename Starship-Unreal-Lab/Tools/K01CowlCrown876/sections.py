"""Locate the outer lip, recessed pocket and forward paint break on the crown."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import BASE,prior,assembly,site
BODY='part_02484'

def sources(side):
    m,r,u=prior.load(BASE,BODY)
    f=np.asarray(m.faces);mat=np.array(list(r['slotAssets']))[m.slots]
    x=f[:,:,0];y=side*f[:,:,1];z=f[:,:,2]
    use=(x.min(1)<-650)&(x.max(1)>-1200)&(y.max(1)>260)&(z.max(1)>240)
    return prior.tree(f[use]),f[use],mat[use]

def cast(bvh,side,x,v):
    p,n,i,d=bvh.ray_cast((x,side*(800+v*.5),800-v*.5),(0,-side,-1))
    return (side*p.y+p.z,np.array(n),i) if p else (np.nan,None,None)
if __name__=='__main__':
    m,piv=assembly();tree,labels=site.make_tree(m,piv)
    for v in range(20,345,15):
        row=[]
        for x in range(-1160,-698,2):
            h,n,i=cast(tree,1,x,v)
            tag=labels[i][:2] if i is not None else ('none','')
            if not row or row[-1][1]!=tag:row.append((x,tag,round(h) if np.isfinite(h) else -1))
        print(v,row)
