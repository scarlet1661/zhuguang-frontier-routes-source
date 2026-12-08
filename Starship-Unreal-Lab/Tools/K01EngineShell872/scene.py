"""Resolve the actual fixed skin below the two removable engine covers."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ShoulderJoint871 import site_fit
from K01ShoulderJoint871.model import build as prior
from mathutils import Vector
site=site_fit.site.survey
OUT=prior.EVIDENCE.parent/HERE.name

def assembly(after=False):
    parts,piv=site_fit.assembly(True)
    if after:
        folder=HERE/'model'
        for key,row in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
            parts[key]=site.fbx.batch_models(folder/row['fbx'],{key})[key]
    return parts,piv

def study():
    parts,piv=assembly()
    tree,labels=site.make_tree(parts,piv)
    cam=site.measure.Camera('stern')
    for y in (530,555,575,605,645,700,750,800):
        row=[]
        for x in range(840,1050,4):
            h,n,i,_=tree.ray_cast(Vector(cam.eye),Vector(cam.ray(x+.5,y+.5)))
            if i is None:continue
            k,s,j=labels[i]
            code=k[-2:]+s.replace('K01_','')
            if not row or row[-1][1]!=code:row.append((x,code,np.round(h).astype(int).tolist()))
        print('PIX',y,row)
    for key,case in [('part_02488','K01ShoulderJoint871'),('part_02479','K01HullArcs867')]:
        m,r,_=prior.load(case,key);f=np.array(m.faces);s=np.array(list(r['slotAssets']))[m.slots]; islands=prior.islands(f[:,:,:3])
        for id in np.unique(islands):
            keep=islands==id;p=f[keep,:,:3];mi=p.min((0,1));ma=p.max((0,1))
            if ma[1]<430 or ma[0]<-1240 or mi[0]>-340:continue
            if keep.sum()<50:continue
            print('ISLAND',key[-2:],int(keep.sum()),list(zip(*np.unique(s[keep],return_counts=True))),mi.round(1),ma.round(1))
        if key.endswith('88'):
            rem=np.isin(islands,np.unique(islands[(s=='K01_Sage')&(f[:,:,2].max(1)>330)]))
            for mode,mask in [('FIX',~rem),('LID',rem)]:
                t=prior.tree(f[mask])
                for x in [-855,-825,-765,-685,-565,-455,-395,-325]:
                    print(mode,x,[round(hit.z,1) if (hit:=t.ray_cast((x,y,430),(0,0,-1))[0]) else None for y in np.arange(295,661,25)])
if __name__=='__main__':study()
