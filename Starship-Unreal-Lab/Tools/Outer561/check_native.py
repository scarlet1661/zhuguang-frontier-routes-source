"""Compare persisted native readbacks outside UE; no lossy rounded hash matching."""
import itertools
from review import *
def main():
    ex=read(E/'combined-native-expected.json');results=[]
    for phase in ('create','reload'):
        r=read(E/'native-precision'/(phase+'.json'));assert r['passed'];meshes=[]
        for part in r['parts']:
            name=part['asset'].rsplit('/',1)[-1];q=ex[name]
            ts=np.asarray(q['triangles']);uv=np.asarray(q['uv']);norm=np.asarray(q['normals']);slots=np.asarray(q['slots'])
            pe=ue=0.;dotmin=1.
            for section in part['sections']:
                vi=np.asarray(section['indices']).reshape(-1,3);vs=np.asarray(section['vertices']);ns=np.asarray(section['normals']);us=np.asarray(section['uv'])
                todo=set(np.flatnonzero(slots==section['slot']));assert len(vi)==len(todo)
                for ix in vi:
                    tri=vs[ix];near=[i for i in todo if np.max(np.abs(ts[i].mean(0)-tri.mean(0)))<.002];match=None
                    for ti in near:
                        for perm in itertools.permutations(range(3)):
                            err=float(np.abs(tri-ts[ti,list(perm)]).max())
                            if err<.002:match=(ti,perm,err);break
                        if match:break
                    assert match,(name,phase,'changed native triangle',tri)
                    ti,perm,err=match;todo.remove(ti);pe=max(pe,err)
                    uerr=float(np.abs(us[ix]-uv[ti,list(perm)]).max());ue=max(ue,uerr);assert uerr<.004,(name,'UV',uerr)
                    actual,expected=ns[ix],norm[ti,list(perm)]
                    dots=np.sum(actual*expected,axis=1)/(np.linalg.norm(actual,axis=1)*np.linalg.norm(expected,axis=1))
                    dm=float(dots.min());dotmin=min(dotmin,dm);assert dm>.999,(name,'normal direction',dm)
                assert not todo
            meshes.append(dict(name=name,triangles=len(ts),positionErrorCm=pe,uvError=ue,normalMinimumDirectionDot=dotmin))
        results.append(dict(phase=phase,parts=meshes))
    write(E/'native-verification.json',dict(passed=True,readbacks=results,unrealVerified=True,gpuVerified=False,installed=False,
        firstAttemptExplanation='Raw SNORM dot included length quantization; second attempted rounded keys split across the .001 boundary. Both failures retained. Final comparison matches raw readback with unchanged .002 cm / .004 UV / .999 direction thresholds.',
        uvPrecisionCorrection='Only Tower/Terminal use full precision UV storage: original half-float max errors .00625/.0075 exceed .004; all source arrays unchanged.',
        assets=read(E/'native-precision/assets.json')))
    print('8 meshes imported/reopened: position, normals, UV and slots independently match; 16 private assets.')
if __name__=='__main__':main()
