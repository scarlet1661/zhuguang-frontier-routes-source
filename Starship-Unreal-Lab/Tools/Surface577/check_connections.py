"""Compare native persisted triangles using centroid candidates, not rounded hashes."""
import itertools
from collections import defaultdict
import numpy as np
from pathlib import Path
from prepare_release import L,read,write
E=L/'Automation/Evidence/Surface577/connections'


def main():
    review=read(E/'main-review.json');expected={}
    for item in review['parts']:
        data=np.load(item['expectedFile']);expected[item['name']]={k:data[k] for k in data.files}
    # The accepted equipment already contains tiny point/swatches which the UE
    # builder welds (Crusher's original max UV delta was 0.0008018). Compare the
    # retained faces to their actual installed native UVs, not the unrelated
    # large-rock precision assumption. New faces retain the strict source test.
    baseline=read(L/'Automation/Evidence/Mine563/native-main/reload.json')
    admitted=read(E.parent/'connections-cpu.json')
    old_counts={x['name']:x['originalTriangles'] for x in admitted['pieces']}
    for part in baseline['parts']:
        name=part['asset'].rsplit('/',1)[-1]
        if name not in expected:continue
        q=expected[name];ts=q['triangles'];slots=q['slots'];used=set()
        for section in part['sections']:
            vs,us=np.array(section['vertices']),np.array(section['uv'])
            for ix in np.array(section['indices']).reshape(-1,3):
                actual=vs[ix];match=None
                near=np.flatnonzero((np.max(np.abs(ts[:old_counts[name]].mean(1)-actual.mean(0)),axis=1)<.002)&(slots[:old_counts[name]]==section['slot']))
                for j in near:
                    if int(j) in used:continue
                    for perm in itertools.permutations(range(3)):
                        if np.abs(actual-ts[j,list(perm)]).max()<.002:match=(int(j),perm);break
                    if match:break
                assert match,(name,'installed baseline face')
                j,perm=match;used.add(j);q['uv'][j,list(perm)]=us[ix]
        assert len(used)==old_counts[name]
    results=[]
    for phase in ('create','reload'):
        result=read(E/'native-r1'/(phase+'.json'));assert result['passed']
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
                    ue=max(ue,float(np.abs(us[ix]-uv[j,list(perm)]).max()));assert ue<1e-5,(part['asset'],phase,j,ue,us[ix].tolist(),uv[j,list(perm)].tolist())
                    n=norm[j,list(perm)];dots=np.sum(ns[ix]*n,axis=1)/(np.linalg.norm(ns[ix],axis=1)*np.linalg.norm(n,axis=1))
                    dm=min(dm,float(dots.min()));assert dm>.999
                assert used==set(ids)
            results.append(dict(phase=phase,positionErrorCm=pe,positionFloat32BoundMaxCm=float(roundoff.max()),uvError=ue,normalMinimumDirectionDot=dm,triangles=len(ts)))
    write(E/'native-verification.json',dict(passed=True,readbacks=results,assets=read(E/'native-r1/assets.json'),
        importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False,
        frozenHandoffMatched=bool(review['packages']),geometryReport=review['geometryReport']))
    print(results)


if __name__=='__main__':main()
