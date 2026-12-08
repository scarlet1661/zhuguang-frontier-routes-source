"""Measure the cowl end and the central tail pressing in common transverse sections."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
def sections():
    m,s,uv=prior.load(BASE,BODY);f=np.asarray(m.faces);slots=np.array(list(s['slotAssets']))[m.slots]
    t=prior.tree(f);cam=site.measure.Camera('stern')
    def hit(o,d):
        p,n,i,_=t.ray_cast(o,d)
        return (np.array(p),slots[i],np.array(n)) if p else (None,None,None)
    for y in [210,230,250,270,290,312,315,316,320,330,345]:
        print('rear',y,[(z,round(p[0],1),str(mat)) for z in [208,217,225,230,237,241,246,250,255,260,266,272,280,287,295,310,320,335]
                 if (v:=hit((-1400,y,z),(1,0,0)))[0] is not None for p,mat,n in [v]])
    for hand in (1,-1):
        pts=f[slots=='K01_Ivory'][:,:,:3].reshape(-1,3);sel=pts[(pts[:,0]>-1165)&(pts[:,0]<-1080)&(np.abs(hand*pts[:,1]-315)<.09)&(pts[:,2]>212)]
        print('edge',hand,np.unique(sel.round(2),axis=0)[::max(1,len(np.unique(sel.round(2),axis=0))//32)].tolist())
    return m,s,uv
if __name__=='__main__':sections()
