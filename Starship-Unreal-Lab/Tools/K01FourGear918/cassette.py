"""Aft bay liner. Coordinates reuse the fore assembly frame; the rim seats into the original pod."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit
def face(mesh,points,normal,slot):
    fit.doors.io.stern.facet(mesh,np.asarray(points,float),np.asarray(normal,float),slot)

def build():
    io=fit.doors.io
    pod=fit.stock.tree(fit.scene()['part_02481'])
    mesh=io.Surface()
    # Flat door landing, folded-body clearance and a splayed flange to the pod.
    def perimeter(rx,ry,cut):
        corners=np.array([(-rx+cut,-ry),(rx-cut,-ry),(rx,-ry+cut),(rx,ry-cut),
                          (rx-cut,ry),(-rx+cut,ry),(-rx,ry-cut),(-rx,-ry+cut)])
        return np.concatenate([np.linspace(a,b,n,endpoint=False) for a,b,n in zip(corners,np.roll(corners,-1,axis=0),[28,4,18,4,28,4,18,4])])
    def ring(rx,ry,z,cut,follow=False):
        xy=perimeter(rx,ry,cut)+[561,180]
        if follow:
            heights=[]
            for x,y in xy:
                q=pod.ray_cast((x-1363,y+160,-165),(0,0,1),145)[0]
                assert q is not None,(x,y)
                heights.append(q.z+57.+.65)
        else:heights=np.full(len(xy),z)
        return np.column_stack((xy,heights))
    inner=ring(49.35,42.4,-61.5,1.2)
    roof=ring(49.35,42.4,-38.5,1.2)
    lip=ring(52.0,44.6,-61.5,2.4)
    bevel=ring(54.5,46.3,-60.3,3.5)
    rim=ring(74.,51.5,0,5.,True)
    for first,second,kind,slot in [(roof,inner,-1,1),(inner,lip,0,0),(lip,bevel,1,0),(bevel,rim,1,0)]:
        for j,a in enumerate(first):
            k=(j+1)%len(first);b=first[k]
            normal=np.array([b[1]-a[1],a[0]-b[0],0])*kind if kind else [0.,0.,-1.]
            face(mesh,[a,b,second[k],second[j]],normal,slot)
    for j,a in enumerate(roof):
        face(mesh,[[561,180,-38.5],a,roof[(j+1)%len(roof)]],[0,0,-1],1)
    key='SM_K01_AftBayCassette'
    model=fit.HERE/'model';model.mkdir(exist_ok=True)
    io.HERE=model;io.ASSET='/Game/K01FourGear918';io.ORIGINS[key]=np.zeros(3)
    row=io.register(key,mesh,{'Shell':'/Game/K01ShellMatch830/Materials/MI_K01_SkirtMetal',
            'Well':'/Game/K01ShellMatch830/Materials/MI_K01_Graphite'},['UVMap','UV1'],
            hashlib.sha256((fit.OUT/'bay-scene.npz').read_bytes()).hexdigest(),{'sourcePivotCm':[0.,0.,0.]})
    (model/'manifest.json').write_text(json.dumps({'parts':{key:row}},indent=2))
    print(key,row['triangles'])

if __name__=='__main__':build()
