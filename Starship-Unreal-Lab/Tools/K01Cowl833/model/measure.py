"""Map measured photo positions to the original visible triangles and ship-space coordinates."""
from pathlib import Path
import json
import sys
from collections import Counter
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
BASE=LAB/'Tools/K01Nozzle832/model'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
COWLS={key:ART/candidate/'fbx'/(key+'.fbx') for key,candidate in (
    ('part_02478','candidate-port-section-p0'),('part_02479','candidate-starboard-section-p0'))}
sys.path.insert(0,str(BASE))
import visibility as prior

def scene():
    rows,parts=prior.reference()
    for key,m in json.loads((BASE/'manifest.json').read_bytes())['parts'].items():
        parts[key]=prior.fbx.batch_models(BASE/m['fbx'])[key]
    for key,src in COWLS.items():
        parts[key]=prior.fbx.batch_models(src)[key]
        assert len(prior.fbx.triangles(parts[key]))==1658
    return rows,parts

def tree(rows,parts):
    vertices=[];indices=[];labels=[];n=0
    for key,m in parts.items():
        v=m['V']*[100,-100,100]+rows.get(key,{'origin':[0,0,0]})['origin']
        if v[:,0].min()>-820: continue
        tri=m['corners'][prior.fbx.triangles(m)]
        vertices.append(v);indices.append(tri+n);n+=len(v)
        slots=np.array(m['slots'])[np.repeat(m['mat'],m['sizes']-2)]
        labels.extend((key,s,i) for i,s in enumerate(slots))
    return BVHTree.FromPolygons(np.concatenate(vertices).tolist(),np.concatenate(indices).tolist(),all_triangles=True),labels

class Camera:
    def __init__(self,view):
        eye,p,y,fov,_=prior.VIEWS[view]
        self.eye=np.array(eye);p,y=np.radians([p,y])
        self.f=np.array([np.cos(p)*np.cos(y),np.cos(p)*np.sin(y),np.sin(p)])
        self.r=np.array([-np.sin(y),np.cos(y),0]);self.u=np.cross(self.f,self.r)
        self.fl=960/np.tan(np.radians(fov/2))
    def ray(self,x,y):
        return self.f+(x-960)*self.r/self.fl-(y-540)*self.u/self.fl
    def intersect(self,x,y,axis,val):
        d=self.ray(x,y)
        return self.eye+d*((val-self.eye[axis])/d[axis])
    def project(self,v):
        d=v-self.eye
        return np.stack([960+(d@self.r)/(d@self.f)*self.fl,540-(d@self.u)/(d@self.f)*self.fl],axis=-1)

def from_board(x,y):
    return (365+(x-14)*268./466.,420+(y-57)*240./418.)

def source_hits():
    rows,parts=scene();bvh,labs=tree(rows,parts);cam=Camera('boarding')
    for y in [80,101,120,145,160,175,196,212,229,251,272,303,330,350,365,380,410,430]:
        seq=[]
        for x in range(65,245,10):
            px,py=from_board(x,y);d=cam.ray(px,py)
            hit,_,i,_=bvh.ray_cast(Vector(cam.eye),Vector(d))
            if hit is None: label='-'
            else:
                key,sl,j=labs[i];label=f'{key[-2:]}:{sl.replace("K01_","")}' 
            if not seq or seq[-1][1]!=label:
                seq.append((x,label,str(np.round(hit,1).tolist()) if hit is not None else ''))
        print(y,seq)
    for x,y in [(94,171),(116,151),(163,102),(216,87),(174,141),(177,161),(197,189),(205,155),(212,157),(241,150),(269,96),(109,194),(134,225),(166,229),(176,236),(176,333),(143,334),(128,354),(111,377),(95,387),(110,406),(144,425),(164,377),(174,353)]:
        px,py=from_board(x,y)
        print('ref',x,y,'screen',int(px),int(py),'Y=615',cam.intersect(px,py,1,615).round().astype(int).tolist(),'X=-1195',cam.intersect(px,py,0,-1195).round().astype(int).tolist())
if __name__=='__main__':source_hits()
