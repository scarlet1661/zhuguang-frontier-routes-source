"""Read-only mother-rock admission; create isolated native import inputs."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
E = L / 'Automation/Evidence/Foundation574'
A = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-foundation-p0'
sys.path[:0] = [str(L/'Tools/Rock568'), str(L/'Tools/Environment571')]
import mesh_delta as fbx
from check_overlap import inside
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2)+'\n').encode())


def box_contacts(tri, lo, hi):
    """13-axis triangle/AABB SAT, including triangles spanning a box."""
    p = tri - (lo+hi)/2
    half = (hi-lo)/2
    edges = np.roll(p,-1,axis=1)-p
    normals = np.cross(edges[:,0],edges[:,1])[:,None,:]
    axes = np.concatenate((np.broadcast_to(np.eye(3),(len(p),3,3)), normals,
                           np.cross(edges[:,:,None,:],np.eye(3)[None,None,:,:]).reshape(-1,9,3)),axis=1)
    lengths = np.linalg.norm(axes,axis=2)
    axes /= np.where(lengths>1e-12,lengths,1)[:,:,None]
    projected = np.einsum('nvi,nai->nav',p,axes)
    radius = np.abs(axes)@half
    separated = (projected.min(2)>radius+.001)|(projected.max(2)<-radius-.001)
    return np.flatnonzero(~separated.any(1))


def main():
    assert not (E/'candidate-cpu.json').exists()
    sums=A/'SHA256SUMS.txt'
    assert sha(sums)=='152994cae36f92f7e1198b68451292bda4b1f4d1814d6bf6fbc5a9c2eb5cc467'
    files=[]
    for line in sums.read_text('utf-8-sig').splitlines():
        h,n=line.split(maxsplit=1);p=A/n.lstrip('*')
        assert p.resolve().is_relative_to(A.resolve()) and sha(p)==h,n
        files.append(p.relative_to(A).as_posix())
    actual={p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}
    assert actual==set(files)|{'SHA256SUMS.txt'}
    asm=read(A/'assembly.json');manifest=read(A/'manifest.json')
    assert sha(L.parent/asm['contract']['path'])==asm['contract']['sha256']
    assert all(manifest[x] is False for x in ('installed','unrealVerified','gpuVerified'))
    row,=asm['rows'];assert row['locationUeCm']==[0,0,0] and row['scale']==1 and row['forcedLod']==1
    assert np.array_equal([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')],np.eye(3))
    source=A/row['fbx'];assert sha(source)==row['fbxSha256']
    m=fbx.arrays(fbx.k.read(source));ts=m['triangles'];site=ts[:,:,[1,0,2]]
    assert m['names']==[x['slot'] for x in row['slots']]
    assert len(ts)==9920<=16000
    counts=np.bincount(m['slots']);assert counts.tolist()==[5463,4457]
    assert np.linalg.norm(np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]),axis=1).min()>.0001
    edges=np.concatenate([m['indices'][:,[0,1]],m['indices'][:,[1,2]],m['indices'][:,[2,0]]])
    _,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert np.all(count==2),'Not a closed two-manifold'
    bounds=np.array([site.reshape(-1,3).min(0),site.reshape(-1,3).max(0)])
    assert np.abs(bounds-row['boundsCm']).max()<.06
    assert np.all(bounds[0]>=[-30000,-22000,-25000]) and np.all(bounds[1]<=[30000,33000,9000])
    # A triangle crossing a box with all three vertices outside must be caught.
    assert box_contacts(np.array([[[-2.,0,0],[2,0,0],[0,2,0]]]),np.full(3,-.5),np.full(3,.5)).tolist()==[0]
    assert not len(box_contacts(np.array([[[2.,2,2],[3,2,2],[2,3,2]]]),np.full(3,-.5),np.full(3,.5)))
    protected=read(L/'Automation/Evidence/Environment571/protection.json')['originalKeepClearCm']
    protected['runtimePad']={'min':[-7000,-6000,-215],'max':[7000,6000,-165]}
    results=[]
    for name,q in protected.items():
        lo,hi=np.array(q['min']),np.array(q['max'])
        hits=box_contacts(site,lo,hi);contained=inside((lo+hi)/2,site)
        results.append(dict(name=name,triangleContacts=len(hits),boxCenterInsideRock=contained))
        assert not len(hits) and not contained,name
    for slot in row['slots']:
        assert sha(L.parent/slot['materialSource']['path'])==slot['materialSource']['sha256']
    native=ts*[1,-1,1];uv=m['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
    name=row['mesh'];mi=[x['material'] for x in row['slots']]
    part=dict(name=name,source=str(source),sourceSHA=sha(source),candidate=row['suggestedAsset'],
              baseline='/Game/World428/Placed/SM_W04_Mine_CutFace',slots=m['names'],materials=mi,triangles=len(ts),fullPrecisionUV=True,
              nativeMin=native.reshape(-1,3).min(0).tolist(),nativeMax=native.reshape(-1,3).max(0).tolist())
    packages=[dict(package=str(A),SHA256SUMS=sha(sums),files=len(actual))]
    write(E/'candidate-cpu.json',dict(passed=True,packages=packages,triangles=len(ts),slots=m['names'],closed=True,protection=results,
        scope='Independent identity, raw FBX/normal/UV/slot/bounds/budget/manifold and triangle-AABB/containment checks. Installed equipment contacts remain author-reported until actual native scene acceptance.',
        authorContactReport=dict(path=str(A/'joints.json'),sha256=sha(A/'joints.json')),installed=False,gpuVerified=False))
    write(E/'main-review.json',dict(passed=True,packages=packages,textures=[],materialInstances={},sharedDependencies=mi,parts=[part]))
    write(E/'native-expected.json',{name:dict(triangles=native.tolist(),normals=(m['normals']*[1,-1,1]).tolist(),uv=uv.tolist(),slots=m['slots'].tolist())})
    baseline=L/'Content/World428/Data/assembly.json';table=read(baseline);before=table['pieces'].copy()
    new={k:row[k] for k in ('id','locationUeCm','xAxisUe','yAxisUe','zAxisUe','scale','forcedLod')}
    new.update(site='belt_mine',asset=row['suggestedAsset'],boundsUeCm=bounds.tolist())
    assert new['id'] not in {x['id'] for x in before}
    table['pieces'].append(new);table['instances']+=1
    assert table['pieces'][:-1]==before and table['instances']==len(table['pieces'])
    write(E/'assembly-candidate.json',table)
    write(E/'assembly-source.json',dict(path=str(baseline),sha256=sha(baseline)))
    for filename in ('import_main.py','native_main.py'):
        s=(L/'Tools/Connections574'/filename).read_text('utf8').replace('Evidence/Connections574','Evidence/Foundation574').replace('World428/Finish572','World428/Foundation574')
        if filename=='import_main.py':s=s.replace('len(assets)==4','len(assets)==1')
        (T/filename).write_bytes(s.encode())
    print('Mother rock identity, 9920 triangles, two materials, watertightness and protected volumes passed; isolated import prepared.')


if __name__=='__main__':main()
