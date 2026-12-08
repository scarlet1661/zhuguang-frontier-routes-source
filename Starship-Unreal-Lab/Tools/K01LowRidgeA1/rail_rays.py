"""Reusable two-camera line-of-sight check, including self-occlusion by the fore rail."""
from pathlib import Path
import json
import sys
import numpy as np
from check_mesh import KEY,LAB,EVID,k1_fbx

EYES={'side': [1266.192681,2310.751,515.187958],'stern':[-3000,2100,1000]}
GROUP=LAB/'Automation/Evidence/K01LowRidgeA1'


def geometry(file,key,origins):
    m=k1_fbx.batch_models(file,{key})[key]
    v=m['V']*[100,-100,100]+origins[key]
    return v[m['corners'][k1_fbx.triangles(m)]]


class Cast:
    def __init__(self,triangles):
        self.a=triangles[:,0]
        self.u=triangles[:,1]-self.a
        self.v=triangles[:,2]-self.a

    def blocks(self,eye,target):
        direction=target-eye
        p=np.cross(direction,self.v)
        den=(self.u*p).sum(1)
        valid=abs(den)>1.e-8
        num=np.where(valid,den,1)
        delta=eye-self.a
        q=np.cross(delta,self.u)
        j=np.einsum('ij,ij->i',delta,p)/num
        k=np.einsum('ij,j->i',q,direction)/num
        s=np.einsum('ij,ij->i',self.v,q)/num
        return bool(np.any(valid&(j>=-1.e-8)&(k>=-1.e-8)&(j+k<=1.00000001)&(s>0)&(s<1.-1.e-7)))


def main():
    ids={r['id']:np.array(r['origin']) for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
    rail=geometry(LAB/'SourceData/FBX/batch_013.fbx','part_02507',ids)
    railcast=Cast(rail)
    base=EVID/'stern-r1/fbx/part_02484.fbx'
    files={'before':base,'r2':GROUP/'model-r2/fbx/part_02484.fbx','r3':GROUP/'model-r3/fbx/part_02484.fbx'}
    if '--r3b' in sys.argv:
        files['r3b']=GROUP/'model-r3b/fbx/part_02484.fbx'
    if '--r3c' in sys.argv:
        files['r3c']=GROUP/'model-r3c/fbx/part_02484.fbx'
    if '--r3d' in sys.argv:
        files={'before':base,'r3d':GROUP/'model-r3d/fbx/part_02484.fbx'}
    casts={k:Cast(geometry(p,KEY,ids)) for k,p in files.items() if p.is_file()}
    data={}
    for view,pos in EYES.items():
        eye=np.array(pos)
        visible={k:[] for k in casts}
        for index,target in enumerate(rail.mean(1)):
            if not railcast.blocks(eye,target):
                for label,hull in casts.items():
                    if not hull.blocks(eye,target):
                        visible[label].append(index)
        data[view]={'visibleFaceIndices':visible,'count':{k:len(v) for k,v in visible.items()}}
        latest='r3d' if 'r3d' in casts else ('r3c' if 'r3c' in casts else ('r3b' if 'r3b' in casts else 'r3'))
        if latest in casts:
            data[view]['baselineFacesRecovered']=len(set(visible['before'])&set(visible[latest]))
    print({k:d['count'] for k,d in data.items()})
    if latest in casts:
        (GROUP/('model-'+latest)/'rail-rays.json').write_text(json.dumps(data,indent=2),encoding='utf8')

if __name__=='__main__':
    main()
