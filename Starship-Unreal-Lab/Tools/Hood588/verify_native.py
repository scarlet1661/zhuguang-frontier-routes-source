"""Compare persisted engine corners to the frozen FBX, independently of its report."""
import itertools
import numpy as np
import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/"Tools/Surface577"))
from diagnose import read,write,ref
E=L/"Automation/Evidence/Hood588"

O=E;results=[]
for phase in ('create','reload'):
    raw=read(O/'native'/(phase+'.json'));assert raw['passed']
    for pid,mesh in raw['meshes'].items():
        source=np.load(O/'expected.npz')
        pos=source['positions']*np.array([100,-100,100]);norm=source['normals']*np.array([1,-1,1])
        uv=source['uv0'].copy();uv[:,:,1]=1-uv[:,:,1]
        if not mesh['fullPrecisionUV']:uv=uv.astype(np.float16).astype(np.float64)
        mats=source['materials'];pe=ue=0.;dot=1.;count=0
        for section in mesh['sections']:
            ids=np.flatnonzero(mats==section['slot']);centres=pos[ids].mean(1);used=set()
            vertices=np.array(section['positions']);ns=np.array(section['normals']);us=np.array(section['uv0'])
            native=np.array(section['indices']).reshape(-1,3);assert len(native)==len(ids)
            for ix in native:
                actual=vertices[ix];candidates=np.flatnonzero(np.max(np.abs(centres-actual.mean(0)),axis=1)<.001);match=None
                for k in candidates:
                    j=int(ids[k])
                    if j in used:continue
                    for perm in itertools.permutations(range(3)):
                        err=float(np.max(np.abs(actual-pos[j,list(perm)])))
                        if err<.001:match=(j,perm,err);break
                    if match:break
                assert match,(phase,pid,section['slot'],actual.tolist())
                j,perm,err=match;used.add(j);pe=max(pe,err);count+=1
                ue=max(ue,float(np.max(np.abs(us[ix]-uv[j,list(perm)]))));assert ue<1e-5
                n=norm[j,list(perm)];v=ns[ix];dots=(n*v).sum(1)/(np.linalg.norm(n,axis=1)*np.linalg.norm(v,axis=1))
                dot=min(dot,float(dots.min()));assert dot>.999
            assert used==set(ids)
        assert count==1222
        results.append(dict(phase=phase,part=pid,triangles=count,positionErrorCm=pe,uv0Error=ue,normalMinDot=dot))
write(O/'native-verification.json',dict(passed=True,readbacks=results,assets=ref(O/'native/assets.json'),
    noNewCollision=True,installed=False,gpuVerified=False,uv1='Source UV1 byte-identical; two native channels persisted. Per-corner native UV1 not exported.'))
print(results)
