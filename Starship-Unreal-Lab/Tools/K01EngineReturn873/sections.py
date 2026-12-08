from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from return_scene import prior
def edges(f,axis,value):
    seg=[]
    for a,b in zip(f.transpose(1,0,2),np.roll(f,-1,axis=1).transpose(1,0,2)):
        d=a[:,axis]-value;e=b[:,axis]-value;hit=(d<0)!=(e<0)
        seg.extend(a[hit]+(b[hit]-a[hit])*(d[hit]/(d[hit]-e[hit]))[:,None])
    return np.array(seg)
def canopy(key='part_02484'):
    m,r,u=prior.load('K01EngineShell872',key);f=np.array(m.faces);s=np.array(list(r['slotAssets']))[m.slots];g=prior.islands(f[:,:,:3]);c=f[:,:,:3].mean(1)
    keep=np.isin(g,np.unique(g[(s=='K01_Ivory')&(c[:,0]<-1010)&(abs(c[:,1])>600)&(c[:,2]>200)]))
    return m,r,u,f,s,keep
if __name__=='__main__':
    m,r,u,f,s,k=canopy();keep=k&(f[:,0,1]>0)
    tree=prior.tree(f[keep])
    for y in [597,600,603,605,610,616,623,625,628]:
        pts=edges(f[keep,:,:3],1,y);print('hood',y,np.round(pts.min(0),1),np.round(pts.max(0),1),len(pts))
        print([(x,round(h.z,1),round(n.y,2),round(n.z,2)) for x in [-1142,-1137,-1127,-1113,-1090,-1055,-1000,-960,-928,-914,-900,-877,-858,-834] if (hit:=tree.ray_cast((x,y,500),(0,0,-1)))[0] and (h:=hit[0]) and (n:=hit[1])])
    m,r,u=prior.load('K01EngineShell872','part_02488');v=np.array(m.faces);s=np.array(list(r['slotAssets']))[m.slots];c=v[:,:,:3].mean(1)
    for x in [-914,-880]:
        for group in [('K01_SageFrame',),('K01_PanelPaint',)]:
            pts=edges(v[np.isin(s,group),:,:3],0,x);print('skin',x,group,[(round(y,1),round(z,1)) for _,y,z in sorted(set(map(tuple,np.round(pts,2))),key=lambda a:a[2]) if z>230 and y>611][::3])

