from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS/'K01NoseCheek883/model'))
from survey_zone import KEY,scene,prior,site
from fairing import flank
BASE='K01NoseCheek883'
def meshes():
    parts,piv=scene()
    parts[KEY]=site.fbx.batch_models(TOOLS/BASE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    return parts,piv
def source():
    # The painted fixed shell has multiple overlapping stock rows; the
    # silhouette of all of them is the installation datum.
    p,v=meshes()
    selected={k:q for k,q in p.items() if k in ['part_02460','part_02461','part_02462','part_02463','part_02464','part_02465','part_02484']}
    skin,_=site.make_tree(selected,v)
    f,row,uv=prior.load(BASE,KEY)
    F=np.array(f.faces);S=np.array(f.slots);labels=list(row['slotAssets'])
    mask=np.isin(S,[labels.index('K01_PressFrame'),labels.index('K01_WindowSeal')])
    return skin,prior.tree(F[mask]),F,S,row,uv
if __name__=='__main__':
    skin,frame,F,S,row,uv=source()
    def probe(key,x,z):
        h=key.ray_cast((x,720,z),(0,-1,0))[0]
        return h.y if h and h.y>100 else None
    for x in [655,667,677,690,710,730,750,770,795,810,830,850,870,882,892,900,910,918,925,935,950,975,1000,1030,1055]:
        zfs=[z for z in range(62,280) if probe(frame,x,z)]
        line=[]
        for z in [-60,-51,-40,-30,-18,-6,4,29,50,70,83,92,105,116]:
            a=probe(skin,x,z);line.append(round(a,1) if a else None)
        print(x,'frame',min(zfs,default=0),'skin',line)
    cam=site.measure.Camera('boarding')
    tree,l=site.make_tree(*meshes())
    for y in (626,630,639,653,663,676,684,691):
        q=[];last=None
        for x in range(1360,1544,3):
            h,n,i,d=tree.ray_cast(cam.eye,cam.ray(x+.5,y+.5));k=(l[i][0].replace(KEY,'forward'),l[i][1]) if h else ('-',)
            if k!=last:q.append((x,k));last=k
        print('pixel',y,q)

