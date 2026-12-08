"""Measure the exported FBX against the previous mounting stations and the engine rings."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sections import split_groups,prior,BODY,OUT,tri_key
from K01CowlRoot878.scene import assembly,site
def main():
    f,slots,oldrec,uv,frame,hood=split_groups()
    new,rec,_=prior.load(HERE.name,BODY);nf=np.asarray(new.faces)
    assert rec['slots']==oldrec['slots'] and rec['pivotCm']==oldrec['pivotCm']
    oldp=f[:,:,:3];newp=nf[:,:,:3]
    def local(p):
        x,y,z=p.transpose(2,0,1);y=abs(y)
        return (x.min(1)<-1095)&(x.max(1)>-1176)&(y.max(1)>235)&(y.min(1)<312)&(z.max(1)>165)&(z.min(1)<255)
    known={tri_key(t) for t in oldp[local(oldp)]}
    changed=np.array([t for t in nf[local(newp)] if tri_key(t[:,:3]) not in known])
    final=prior.tree(nf)
    previous=prior.tree(f)
    parts,piv=assembly()
    out={}
    for s,nozzle in ((1,'part_02476'),(-1,'part_02475')):
        ds=oldp[hood[s*oldp[hood,:,1].mean(1)>0]].reshape(-1,3).astype(float)
        coords=ds[(ds[:,0]>-1128)&(ds[:,0]<-1095)&(ds[:,2]>240.)]
        # Upper-edge witnesses on the inboard cap and the outboard source
        # section share lateral coordinates with the original 67 cm extension.
        preserved=[]
        for target in (248.,315.):
            sortedpts=coords[np.argsort(abs(s*coords[:,1]-target))]
            for p in sortedpts:
                hit=final.find_nearest(p.tolist())
                if hit[3]<.012 and abs(s*p[1]-target)<.45:
                    preserved.append((p,np.asarray(hit[0])))
                    break
        assert len(preserved)==2,(s,coords.min(0),coords.max(0))
        span=[float(abs(preserved[1][j][1]-preserved[0][j][1])) for j in (0,1)]
        assert abs(span[0]-span[1])<.02,(s,span)
        close=prior.tree(changed[changed[:,:,1].mean(1)*s>0])
        ring=site.make_tree({nozzle:parts[nozzle]},piv)[0]
        assert len(close.overlap(ring))==0
        checks=[]
        samples=json.loads((OUT/'forming.json').read_bytes())['profile'+str(s)]
        for p in samples:
            h=final.ray_cast((-1270.,s*p[1],p[2]),(1,0,0))[0]
            old=previous.ray_cast((-1270.,s*p[1],p[2]),(1,0,0))[0]
            assert h is not None
            checks.append({'yCm':p[1],'zCm':p[2],'oldFirstX':None if old is None else float(old.x),'newFirstX':float(h.x)})
        out[str(s)]=dict(oldWitnessSpanCm=round(span[0],3),newWitnessSpanCm=round(span[1],3),witnesses=[p.tolist() for p,_ in preserved],ringContacts=0,visibleFrontSection=checks)
    (OUT/'width-and-return.json').write_text(json.dumps(out,indent=2))
    print(out,flush=True)
if __name__=='__main__':main()
