"""Persisted native triangles, source positions/UVs and corrected outward normals."""
import itertools
import numpy as np
from check_large_panels import O,read,write,ref

data=np.load(O/'expected-corrected.npz')
ts=data['positions']*np.array([100,-100,100]);ns=data['normals']*np.array([1,-1,1])
uv=data['uv0'].copy();uv[:,:,1]=1-uv[:,:,1]
slots=data['materials'];reports=[]
for phase in ('create','reload'):
    r=read(O/'native-r2'/(phase+'.json'));assert r['passed']
    mesh=r['candidate'];full=r['fullPrecisionUV']
    expected_uv=uv if full else uv.astype(np.float16).astype(np.float64)
    pe=ue=0.;minimum=1.;count=0
    for section in mesh['sections']:
        ids=np.flatnonzero(slots==section['slot']);centroids=ts[ids].mean(axis=1);used=set()
        pos=np.array(section['positions']);normal=np.array(section['normals']);tex=np.array(section['uv0'])
        indices=np.array(section['indices']).reshape(-1,3)
        assert len(indices)==len(ids)
        for ix in indices:
            actual=pos[ix];near=np.flatnonzero(np.max(np.abs(centroids-actual.mean(0)),axis=1)<.001);match=None
            for local in near:
                j=int(ids[local])
                if j in used:continue
                for permutation in itertools.permutations(range(3)):
                    err=float(np.abs(actual-ts[j,list(permutation)]).max())
                    if err<.001:match=(j,permutation,err);break
                if match:break
            assert match,('native-position',phase,section['slot'],actual.tolist())
            j,permutation,err=match;used.add(j);pe=max(pe,err);count+=1
            ue=max(ue,float(np.abs(tex[ix]-expected_uv[j,list(permutation)]).max()))
            assert ue<1e-5,('native-UV',phase,j,ue)
            n=ns[j,list(permutation)];dots=(normal[ix]*n).sum(axis=1)/(np.linalg.norm(normal[ix],axis=1)*np.linalg.norm(n,axis=1))
            minimum=min(minimum,float(dots.min()));assert minimum>.999,('native-normal',phase,j,minimum)
        assert used==set(ids)
    assert count==7443
    reports.append(dict(phase=phase,triangles=count,positionErrorCm=pe,uvError=ue,minimumNormalDot=minimum,
        twoUVChannelsPersisted=mesh['uvChannels']==2,uv0Quantization='float16' if not full else 'float32'))
write(O/'native-verification.json',dict(passed=True,readbacks=reports,assets=ref(O/'native-r2/assets.json'),
    correction=ref(O/'corrected/correction.json'),unrealVerified=True,gpuVerified=False,installed=False,
    uv1Scope='Source UV1 associations preserved exactly; both native channels persisted. Native per-corner UV1 not exported by the existing Python API.'))
print(reports)
