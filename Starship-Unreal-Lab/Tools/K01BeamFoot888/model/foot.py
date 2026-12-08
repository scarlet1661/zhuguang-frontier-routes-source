from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS/'K01NoseCheek883/model'))
from survey_zone import KEY,prior,site,scene
BASE='K01RubRail887'
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
def assembly():
    parts,piv=scene()
    for key in (KEY,'part_02487','part_02488'):
        parts[key]=site.fbx.batch_models(TOOLS/BASE/'model'/(key+'.fbx'),{key})[key]
    return parts,piv
def stock():
    mesh,row,uv=prior.load(BASE,KEY)
    f,s=np.asarray(mesh.faces),np.asarray(mesh.slots);groups=prior.islands(f[:,:,:3])
    chosen=[]
    for g in np.unique(groups):
        idx=np.flatnonzero(groups==g);p=f[idx,:,:3];lo=p.min((0,1));hi=p.max((0,1))
        if abs(lo[0]-122)<.02 and hi[0]>900 and lo[1]>200 and hi[2]<90:chosen.append(idx)
    assert len(chosen)==1
    return mesh,row,uv,f,s,chosen[0]
def survey():
    mesh,row,uv,f,s,idx=stock();parts,piv=assembly()
    tree,labels=site.make_tree(parts,piv)
    cam=site.measure.Camera('boarding')
    for y in [595,600,605,610,615,620,625,630,635,640]:
        rows=[]
        for x in range(956,1007,2):
            q,n,i,_=tree.ray_cast(cam.eye,cam.ray(x+.5,y+.5))
            label=(labels[i][0][-6:],labels[i][1]) if q else None
            if not rows or rows[-1][1]!=label:rows.append((x,label,np.round(q,1).tolist() if q else None))
        print('PIX',y,rows)
    other=np.ones(len(f),bool);other[idx]=False
    jamb=prior.tree(f[other]);beam=prior.tree(f[idx])
    for z in [-4,1,10,19,24,30,35,40,45,50,60,70,80,95]:
        line=[]
        for x in [111,114,116,118,120,122.05,124,128,134,138,145,150,155,160,166,174,183,194,209]:
            q=jamb.ray_cast((x,650,z),(0,-1,0),350)[0]
            b=beam.ray_cast((x,650,z),(0,-1,0),350)[0]
            line.append((round(q.y,1) if q else None, round(b.y,1) if b else None))
        print('Z',z,line)
    for x in [122,129,139,156,183,196,217,254]:
        a=f[idx,:,:3].reshape(-1,3);m=abs(a[:,0]-x)<.18
        print('ring',x,np.unique(a[m][:,1:].round(1),axis=0).tolist())
if __name__=='__main__':survey()
