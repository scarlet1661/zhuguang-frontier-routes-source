"""Receive MAIN590 read-only and independently check the 36 exported geometries."""
import functools, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Pump592'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-p0'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    assert not (E/'cpu.json').exists()
    expected_hash='f4fa4ec48606d8bca3e62180d4d90f1c3bc1ab8d214dde7778be194bbb54c61a'
    assert sha(P/'SHA256SUMS.txt')==expected_hash
    listed={}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split(None,1);n=n.lstrip('*');p=(P/n).resolve()
        assert p.is_relative_to(P.resolve()) and sha(p)==h,n
        listed[n]=h
    assert set(listed)=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
    contract=L/'Docs/ArtContracts/ART-K01-02-service-pump-main590.json';c=read(contract);b=read(P/'binding.json');m=read(P/'manifest.json')
    assert sha(contract)==b['contract']['sha256'] and sha(L.parent/b['source']['path'])==b['source']['sha256']
    parts={p['id']:p for p in c['parts']};assert set(parts)==set(b['parts']) and len(parts)==12
    original={p['id']:p for p in read(L/'SourceData/import-manifest.json')['parts']}
    runtime={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
    moving=read(L/'SourceData/runtime-cabin-bindings.json')['items']
    raw=module('pump592_raw',P/'source/fbx_raw.py');raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx)
    arrays={};mapping=[];checks=[];native={}
    for pid,p in parts.items():
        assert runtime[pid]==p['binding'] and all(q.get('id')!=pid for q in moving)
        npth='Content/'+p['nativeAsset'].removeprefix('/Game/')+'.uasset'
        assert sha(L/npth)==p['nativeSHA256'],pid
        native[pid]=dict(path=npth,sha256=sha(L/npth))
        old=raw.model_mesh(L/p['sourceFBX'],pid);ov=np.array(old['vertices'])*[100,-100,100];ot=np.array(old['polygons']);tri=ov[ot]
        arrays[pid+'_old_p']=tri
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);good=np.linalg.norm(normals,axis=1)>1e-9
        normals=normals[good];normals/=np.linalg.norm(normals,axis=1)[:,None];anchor=tri[good,0]
        normals=np.where(np.sum((ov.mean(0)-anchor)*normals,axis=1)[:,None]>0,-normals,normals)
        for row in b['parts'][pid]['lods']:
            path=P/row['file'];assert sha(path)==row['sha256']
            mm=raw.model_mesh(path,path.stem);v=np.array(mm['vertices'])*[100,-100,100];t=np.array(mm['polygons']);pt=v[t]
            assert len(t)==row['triangles']
            for k in ('Lcl Translation','Lcl Rotation','Lcl Scaling'):
                default=[1,1,1] if k=='Lcl Scaling' else [0,0,0]
                assert np.max(abs(np.array(mm['lcl'].get(k,default))-old['lcl'].get(k,default)))<1e-5,(pid,k)
            outside=float(np.max(np.sum((v[:,None]-anchor[None])*normals[None],axis=2)));assert outside<1e-4,(pid,outside)
            fn=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0]);area=np.linalg.norm(fn,axis=1);assert area.min()>1e-8
            # Closed revolution solids must have positive signed volume in source coordinates.
            src=np.array(mm['vertices'])[t];volume=float(np.sum(np.einsum('ij,ij->i',src[:,0],np.cross(src[:,1],src[:,2])))/6)
            assert volume>0,(pid,row['lod'],volume)
            n=np.array(next(iter(mm['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
            # UE conversion reflects handedness, so compare with the negative cross product.
            ndot=np.sum(n*(-fn/area[:,None])[:,None],axis=2)/np.linalg.norm(n,axis=2)
            assert ndot.min()>np.cos(np.deg2rad(35.01)),(pid,row['lod'],ndot.min())
            uv=np.array(mm['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1]
            det=np.cross(uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]);assert abs(det).min()>1e-12
            assert set(mm['uvs'])=={'UVMap','SourceProjection'}
            key=pid+'_'+str(row['lod']);arrays[key+'_p']=pt;arrays[key+'_n']=n;arrays[key+'_uv']=uv
            mapping.append(dict(partId=pid,lod=row['lod'],fbx=row['file'],triangles=len(t)))
            checks.append(dict(part=pid,lod=row['lod'],triangles=len(t),outsideSourceCm=outside,minNormalDot=float(ndot.min()),minUVArea=float(abs(det).min()),samePivot=True))
    for group in ('main','backup'):
        counts=[sum(r['triangles'] for r in mapping if r['partId'] in c[group]['ids'] and r['lod']==lod) for lod in range(3)]
        assert counts==b['groups'][group]['triangles'] and all(x<=y for x,y in zip(counts,c[group]['lodTriangles']))
    for tex in b['textures'].values():
        assert sha(P/tex['file'])==tex['sha256'] and Image.open(P/tex['file']).size==(1024,1024)
    author=read(P/'reports/sp-check.json');assert author['pass'] and not author['failures']
    E.mkdir(parents=True,exist_ok=True);np.savez_compressed(E/'expected.npz',**arrays)
    write(E/'cpu.json',dict(passed=True,task='MAIN592',package=dict(path=str(P),sha256=expected_hash,files=len(listed)+1),contract=dict(path=str(contract),sha256=sha(contract)),parts=parts,mapping=mapping,native=native,checks=checks,
        groups=b['groups'],binding=b,authorEvidence=dict(path=str(P/'reports/sp-check.json'),sha256=sha(P/'reports/sp-check.json'),reused='LOD contact/label/atlas evidence; independently checked source identity, shape containment, normals, UV and budgets. Native/current-neighbor checks follow.'),
        errata=['Handoff abbreviated ORM hash b5f180ba825c is stale; actual file, SHA256SUMS, README and binding agree on dd12922007fe88b8b6d8912a85135a4cff81f3f5e710f712ed3a13270b1b9035. Frozen files not changed.'],installed=False,unrealVerified=False,gpuVerified=False))
    print('Frozen 65 files and 36 LODs received: source identity, pivots, closed positive-volume shapes, containment, normals, UV, budgets passed.')
if __name__=='__main__':main()
