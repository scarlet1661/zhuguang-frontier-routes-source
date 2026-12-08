"""Compare reopened native normal/tangent buffers with the authored FBX basis."""
import sys
sys.dont_write_bytecode=True
import common as c
import numpy as np
sys.path.insert(0,str(c.PACKAGE.parent/'source-starboard-surface-p0'))
import k1_fbx
import k6_fbxio as fx

def main():
    raw=k1_fbx.batch_models(str(c.FBX),wanted={'part_02488'})['part_02488']
    geo=next(n for n in fx.read(str(c.FBX))['top'] if n.name=='Objects').one('Geometry')
    tangents=fx.value(geo.find('LayerElementTangent')[0].one('Tangents').props[0]).reshape(-1,3)
    p=raw['V'][raw['corners']] * np.array([100.,-100.,100.])
    normals=raw['N'] * np.array([1.,-1.,1.])
    tangents=tangents * np.array([1.,-1.,1.])
    groups={}
    for i,v in enumerate(p):groups.setdefault(tuple(np.round(v,2)),[]).append(i)
    rows=c.read(c.ROOT/'native/reload-buffer.json')['after']
    errors=[]; t_errors=[]; distances=[]
    unit=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-15)
    for row in rows:
        pos=np.asarray(row['p']); candidates=groups.get(tuple(np.round(pos,2)))
        if candidates is None:
            d=np.linalg.norm(p-pos,axis=1); candidates=np.flatnonzero(d<.002).tolist()
        c.require(bool(candidates),'Native vertex has no source corner')
        ns=unit(normals[candidates]);ts=unit(tangents[candidates])
        ne=np.degrees(np.arccos(np.clip(ns@unit(np.array(row['n'])),-1,1)))
        te=np.degrees(np.arccos(np.clip(ts@unit(np.array(row['t'])),-1,1)))
        best=int(np.argmin(ne+te))
        errors.append(float(ne[best]));t_errors.append(float(te[best]))
        distances.append(float(np.linalg.norm(p[candidates[best]]-pos)))
    result=dict(task='MAIN427',corners=len(rows),maxPositionErrorCm=max(distances),
        maxNormalErrorDeg=max(errors),maxTangentErrorDeg=max(t_errors),
        limits=dict(positionCm=.002,basisDeg=1),passed=False)
    result['passed']=max(distances)<=.002 and max(errors)<=1 and max(t_errors)<=1
    c.write(c.ROOT/'native/basis-check.json',result)
    c.require(result['passed'],str(result));print(result)

if __name__=='__main__':main()
