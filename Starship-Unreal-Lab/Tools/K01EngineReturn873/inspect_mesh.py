from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from return_scene import assembly,OUT,site,prior
from K01HullJoints866 import clay
parts,piv=assembly()
report={}
for sign,k in [(1,'part_02479'),(-1,'part_02478')]:
    m,r,uv=prior.load('K01EngineReturn873',k);f=np.asarray(m.faces);s=np.asarray(list(r['slotAssets']))[m.slots]
    shell=f[~np.isin(s,['mat_0237','mat_0239'])]
    rotor={n:raw for n,raw in parts.items() if ('K01_NozzleSilver' in raw['slots'] or n in ('part_02511','part_02512')) and
           sign*(raw['V']*[100,-100,100]+piv[n])[:,1].mean()>0}
    t,l=site.make_tree(rotor,piv)
    contacts=prior.tree(shell).overlap(t)
    def paint(case):
        m,r,u=prior.load(case,'part_02484');g=np.asarray(m.faces);sl=np.array(list(r['slotAssets']))[m.slots]
        c=g[:,:,:3].mean(1)
        return g[(sl=='K01_Ivory')&(c[:,1]*sign>161)&(c[:,0]<-735)]
    def signature(f):
        return tuple(sorted(tuple(p) for p in np.rint(f[:,:3]*100).astype(int)))
    baseline=set(map(signature,paint('K01EngineShell872')))
    newwhite=np.array([f for f in paint('K01EngineReturn873') if signature(f) not in baseline])
    whitecontacts=prior.tree(newwhite).overlap(t)
    def boundary(tris):
        result=set()
        for f in tris:
            for a,b in zip(f,np.roll(f,-1,axis=0)):
                edge=tuple(sorted((tuple(np.rint(a[:3]*100).astype(int)),tuple(np.rint(b[:3]*100).astype(int)))))
                if edge in result:result.remove(edge)
                else:result.add(edge)
        return result
    shared=boundary(newwhite)&boundary(f[s=='K01_SageFrame'])
    lengths={}
    for surface,lo,hi in [('shoulder',207,286),('sill',4,16)]:
        lengths[surface]=round(sum(np.linalg.norm(np.subtract(b,a))*.01 for a,b in shared
            if lo*100<=a[2]<=hi*100 and max(a[0],b[0])<-81200),1)
    print(k,'web/hood contacts',len(contacts),len(whitecontacts),'common edges, cm',lengths)
    report[k]=dict(intersectingTriangles=len(contacts)+len(whitecontacts),nozzles=sorted(rotor),matchedBoundaryCm=lengths)

(OUT/'nozzle-clearance.json').write_text(json.dumps(report,indent=2))
out=OUT/'review';out.mkdir(exist_ok=True,parents=True)
clay.main((parts,piv),out,solid=True,views=[('near',(-9.28,-5.48,1.44),(-1,-.79,.56),8.6),
                                          ('far',(-9.28,5.48,1.44),(-1,.87,.42),8.6)])
assert all(r['intersectingTriangles']==0 for r in report.values())
