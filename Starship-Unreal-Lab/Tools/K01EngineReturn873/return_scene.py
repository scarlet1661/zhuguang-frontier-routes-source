"""Register the cowl, louver and rail receiving edges on the accepted 872 assembly."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872 import scene as old
prior,site=old.prior,old.site
OUT=old.OUT.parent/HERE.name
def assembly(after=True):
    parts,piv=old.assembly(True)
    if after:
        root=HERE/'model'
        for key,row in json.loads((root/'manifest.json').read_bytes())['parts'].items():
            parts[key]=site.fbx.batch_models(root/row['fbx'],{key})[key]
    return parts,piv

def survey():
    for k in ('part_02484','part_02488'):
        m,row,uv=prior.load('K01EngineShell872',k);f=np.array(m.faces);s=np.array(list(row['slotAssets']))[m.slots];p=f[:,:,:3]
        g=prior.islands(p);c=p.mean(1)
        for i in np.unique(g[(c[:,0]<-875)&(c[:,0]>-1150)&(c[:,1]>580)&(c[:,2]>203)]):
            a=p[g==i];print(k,int(i),len(a),a.min((0,1)).round(1),a.max((0,1)).round(1),set(s[g==i]))
        if k.endswith('88'):
            t=prior.tree(f)
            for x in [-955,-945,-935,-925,-915,-905,-895,-878]:
                print('wall',x,[(z,round(h.y,2),s[i]) for z in [-25,0,9,12,33,80,155,201,223,235,247,252,258,262,268] if (hit:=t.ray_cast((x,760,z),(0,-1,0)))[0] and (h:=hit[0]) and (i:=hit[2]) is not None and h.y>580])
    parts,piv=assembly(False);t,labels=site.make_tree(parts,piv);cam=site.measure.Camera('stern')
    for x,y in [(850,520),(855,531),(850,535),(845,535),(837,534),(832,541),(890,502),(913,501),(921,497),(935,495),(954,490),(945,550),(969,591),(964,584),(959,580),(925,763)]:
        h,n,i,d=t.ray_cast(cam.eye,cam.ray(x+.5,y+.5));print('pixel',x,y,labels[i],np.round(h,1))
if __name__=='__main__':survey()
