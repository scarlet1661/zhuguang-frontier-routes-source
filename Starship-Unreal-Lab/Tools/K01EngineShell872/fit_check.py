"""Probe the installed-shape candidate decks, access clearances and both native socket envelopes."""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembly,OUT,site,prior
def main():
    parts,piv=assembly(True);tree,labels=site.make_tree(parts,piv);report={}
    for side in [-1,1]:
        leg='part_02479' if side==1 else 'part_02478'
        skin='part_02488' if side==1 else 'part_02487'
        mesh,row,uv=prior.load('K01EngineShell872',leg)
        f=np.asarray(mesh.faces);ss=np.array(list(row['slotAssets']))[mesh.slots]
        web=f[np.isin(ss,['K01_CastSlate','K01_SageFrame','K01_LipShade'])]
        assert len(web)>0
        # Choose by measured pivot/centroid rather than assuming the numbering convention.
        rotor={}
        for k in {k for k in parts if 'K01_NozzleSilver' in parts[k]['slots']}|{'part_02511','part_02512'}:
            raw=parts[k];p=raw['V']*[100,-100,100]+piv[k]
            if side*p[:,1].mean()>0:rotor[k]=raw
        rotorTree,_=site.make_tree(rotor,piv)
        overlaps=prior.tree(web).overlap(rotorTree)
        assert not overlaps,(leg,overlaps)
        pts=np.unique(web[:,:,:3].reshape(-1,3),axis=0)
        clearance=min(rotorTree.find_nearest(p)[3] for p in pts)
        casts=[]
        for x,y in [(-742,402),(-705,481),(-540,389),(-447,387),(-782,350),(-630,344),(-514,453)]:
            hit,n,i,d=tree.ray_cast((x,side*y,500),(0,0,-1))
            casts.append((x,y,labels[i][:2],round(hit.z,2)))
        report[leg]=dict(nozzleSurfaces=list(rotor),nozzleCrossings=len(overlaps),nearestSampleCm=round(clearance,2),
                         verticalSections=casts)
    print(report)
    (OUT/'joint-fit.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
