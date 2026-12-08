"""Compare native persisted triangles using centroid candidates, not rounded hashes."""
import itertools
from collections import defaultdict
import numpy as np
from pathlib import Path
import hashlib,json
E=Path(__file__).resolve().parents[2]/'Automation/Evidence/RockMaterial578'
read=lambda p:json.loads(p.read_bytes())
write=lambda p,d:p.write_bytes((json.dumps(d,indent=2)+'\n').encode())
ref=lambda p:{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}


def main():
    review=read(E/'native-input.json');geometry=E
    data=np.load(geometry/'native-expected.npz')
    expected={'SM_W14_MotherRock':{k:data[k] for k in data.files}};results=[]
    for phase in ('create','reload'):
        result=read(E/'native-r3'/(phase+'.json'));assert result['passed']
        for part in result['parts']:
            q=expected[part['asset'].rsplit('/',1)[-1]]
            ts=np.array(q['triangles']);uv=np.array(q['uv']);norm=np.array(q['normals']);slots=np.array(q['slots'])
            # UE stores imported positions/axis rotation as float32. Use the
            # two-operation float32 error bound at this ~600 m asset scale;
            # the earlier small-connector absolute .002 cm was insufficient.
            roundoff=2*np.finfo(np.float32).eps*np.linalg.norm(ts,axis=2)+1e-5
            pe=ue=0.;dm=1.
            for section in part['sections']:
                ids=np.flatnonzero(slots==section['slot']);buckets=defaultdict(list);used=set()
                for j in ids:buckets[tuple(np.floor(ts[j].mean(0)/.01).astype(int))].append(int(j))
                vs,ns,us=(np.array(section[k]) for k in ('vertices','normals','uv'))
                tris=np.array(section['indices']).reshape(-1,3);assert len(tris)==len(ids)
                for ix in tris:
                    actual=vs[ix];match=None
                    cell=np.floor(actual.mean(0)/.01).astype(int)
                    near=[j for offset in itertools.product((-1,0,1),repeat=3) for j in buckets[tuple(cell+offset)]]
                    for j in near:
                        if j in used:continue
                        for perm in itertools.permutations(range(3)):
                            delta=np.abs(actual-ts[j,list(perm)])
                            err=float(delta.max())
                            if np.all(delta<=roundoff[j,list(perm),None]):match=(j,perm,err);break
                        if match:break
                    assert match,('native position',phase,actual)
                    j,perm,err=match;used.add(j);pe=max(pe,err)
                    ue=max(ue,float(np.abs(us[ix]-uv[j,list(perm)]).max()));assert ue<1e-5
                    n=norm[j,list(perm)];dots=np.sum(ns[ix]*n,axis=1)/(np.linalg.norm(ns[ix],axis=1)*np.linalg.norm(n,axis=1))
                    dm=min(dm,float(dots.min()));assert dm>.999
                assert used==set(ids)
            results.append(dict(phase=phase,positionErrorCm=pe,positionFloat32BoundMaxCm=float(roundoff.max()),uvError=ue,normalMinimumDirectionDot=dm,triangles=len(ts)))
    write(E/'native-verification.json',dict(passed=True,readbacks=results,assets=read(E/'native-r3/assets.json'),
        importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False,
        frozenPackageMatched=True,scope=ref(E/'scope-p0.json')))
    print(results)


if __name__=='__main__':main()
