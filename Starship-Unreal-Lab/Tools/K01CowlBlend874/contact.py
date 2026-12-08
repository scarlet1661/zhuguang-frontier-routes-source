"""Compare any nozzle contacts within the edited projection with the same 873 meshes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import numpy as np
from K01CowlBlend874.survey import assembly,site,prior
from K01CowlBlend874.model.build import bounds,X0,X1
def groups(case,keys,side):
    result={}
    for k in keys:
        m,spec,uv=prior.load(case,k);f=np.asarray(m.faces);names=np.array(list(spec['slotAssets']))[m.slots]
        x,y,z=f[:,:,0],side*f[:,:,1],f[:,:,2]
        v=y-z;h=y+z;a,b=bounds(x)
        take=np.logical_and.reduce([s.max(axis=1)>-.001 for s in (x-X0,X1-x,v-a,b+103-v,h-(720.-.1*(x+730)))])
        for n in set(names[take]):result[k,n]=f[take&(names==n)]
    return result
def main():
    m,piv=assembly()
    for side in [1,-1]:
        ks=['part_02484',('part_02479' if side==1 else 'part_02478'),('part_02488' if side==1 else 'part_02487')]
        rotor={k:r for k,r in m.items() if ('K01_NozzleSilver' in r['slots'] or k in ('part_02511','part_02512')) and side*np.mean((r['V']*[100,-100,100]+piv[k])[:,1])>0}
        nozzle,_=site.make_tree(rotor,piv)
        for case in ('K01EngineReturn873','K01CowlBlend874'):
            for k,f in groups(case,ks,side).items():
                hits=prior.tree(f).overlap(nozzle)
                if hits:
                    p=f[np.unique([i for i,j in hits]),:,:3]
                    print(case,k,len(hits),'bounds',p.min((0,1)).round(1),p.max((0,1)).round(1))
if __name__=='__main__':main()
