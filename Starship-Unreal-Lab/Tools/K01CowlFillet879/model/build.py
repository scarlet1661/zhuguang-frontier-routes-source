"""Press the inboard rim of both engine arches into the side of the rear service frame."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01CowlRoot878.model.build import bridge_indices,ease,front_height
from K01CowlInboard877.scene import BODY,prior
from K01EngineShell872.model.build import divide
from K01CowlFillet879.frame_check import frame_faces
CASE=HERE.parent.name
BASE='K01CowlInboard877'

def shape(p,side):
    x,y,z=p.T
    station=side*y
    d=np.maximum(315.-station,0.)
    front=-1144.-.018*d-.00162*d*d
    depth=front_height(station)+.68*(x-front)-z
    lower=ease(depth/8.7)
    # The lower silhouette of the socket is a concave radius of 28 cm,
    # tangent to the arch at the outboard end and to the frame at the foot.
    travel=np.clip((283.5-station)/28.,0.,.995)
    fillet=28.*(1.-np.sqrt(1.-travel*travel))
    rise=6.5*ease((300.-station)/48.)
    # Follow the projecting front of the real service bezel (outboard of
    # its fastener line). The painted edge keeps its full reach into the rim.
    aft=3.2*ease((305.-station)/48.)
    return np.column_stack((x-aft,y,z+rise-fillet*lower))

def make():
    mesh,spec,uv=prior.load(BASE,BODY)
    f=np.array(mesh.faces);slots=np.array(mesh.slots)
    fixed,fixed_spec,_=prior.load('K01CowlCrown876',BODY)
    ids=bridge_indices(np.array(fixed.faces),f)
    selected=np.zeros(len(f),bool);selected[ids]=True
    out=prior.io.Surface();out.faces=list(f[~selected]);out.slots=list(slots[~selected])
    for side in [1,-1]:
        faces=[];mats=[]
        for i in ids[side*f[ids,:,1].mean(1)>0]:
            fragments=[f[i]]
            # Extra sections around the foot of the radius, where it turns down.
            for station in (257.,258.,259.,259.3,260.,261.,262.,264.,267.,270.,274.,280.):
                if station<min(side*f[i,:,1]) or station>max(side*f[i,:,1]):continue
                split=[]
                for poly in fragments:
                    split.extend(q for q in divide(poly,side*poly[:,1]-station) if q is not None)
                fragments=split
            for poly in fragments:
                for j in range(1,len(poly)-1):
                    t=poly[[0,j,j+1]]
                    if np.linalg.norm(np.cross(t[1,:3]-t[0,:3],t[2,:3]-t[0,:3]))>.006:
                        faces.append(t);mats.append(slots[i])
        new=np.array(faces);v=new.reshape(-1,10);xyz=v[:,:3].copy()
        jac=np.stack([(shape(xyz+k,side)-shape(xyz-k,side))/.04 for k in .02*np.eye(3)],axis=2)
        assert np.linalg.det(jac).min()>.985
        v[:,3:6]=prior.unit(np.linalg.solve(jac.transpose(0,2,1),v[:,3:6,None])[:,:,0])
        v[:,:3]=shape(xyz,side)
        # Pick up the interpolated normal of the painted bezel through the
        # rolled foot. Keep the profile and its contacts entirely geometric.
        rim=frame_faces(fixed,fixed_spec,side)
        surface=prior.tree(rim)
        for k in np.flatnonzero(side*v[:,1]<276.):
            loc,_,index,dist=surface.find_nearest(v[k,:3].tolist(),6.)
            if loc is None:continue
            t=rim[index]
            b=np.linalg.lstsq((t[1:,:3]-t[0,:3]).T,np.array(loc)-t[0,:3],rcond=None)[0]
            n=prior.unit(t[0,3:6]+b@(t[1:,3:6]-t[0,3:6]))
            w=.8*float(ease(1.-dist/6.))*float(ease((np.dot(v[k,3:6],n)+.15)/.7))
            v[k,3:6]=prior.unit((1.-w)*v[k,3:6]+w*n)
        for t,m in zip(new,mats):out.add(t,m)
    prior.io.HERE=HERE
    prior.io.ASSET=spec['asset'].split('/Meshes/')[0]
    prior.io.ORIGINS[BODY]=np.array(spec['pivotCm'])
    row=prior.io.register(BODY,out,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:row}},indent=2))
    print('Triangles:',row['triangles'],flush=True)

if __name__=='__main__':make()
