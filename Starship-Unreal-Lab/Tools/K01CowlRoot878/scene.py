"""Current outer skin and the central receiver, in ship centimetres."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlInboard877.scene import assembly as previous,overlay,prior,site,BODY
BASE='K01CowlInboard877'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
def assembly(after=False):
    parts,piv=previous(True)
    if after:overlay(parts,HERE.name)
    return parts,piv
def receiver(side):
    mesh,record,_=prior.load('K01CowlCrown876',BODY)
    fs=np.array(mesh.faces);p=fs[:,:,:3];y=p[:,:,1]*side
    keep=(y.min(1)<314.5)&(y.max(1)>193)&(p[:,:,0].min(1)<-1050)&(p[:,:,0].max(1)>-1190)&(p[:,:,2].max(1)>150)
    return prior.tree(fs[keep]),fs[keep],np.array(list(record['slotAssets']))[np.array(mesh.slots)[keep]]
if __name__=='__main__':
    tr,f,labels=receiver(1)
    for y in [240,248,256,262,268,274,280,286,293,300,310,315]:
        print(y,[(z,round(h.x,1),str(labels[i]).replace('K01_','')) for z in (180,194,210,222,230,239,245,252,260,269,278,291,307)
                 if (hit:=tr.ray_cast((-1300,y,z),(1,0,0)))[0] and (h:=hit[0]) and (i:=hit[2]) is not None])
