"""Read the frozen MAIN595 delivery; stage checks outside the author package."""
import functools, hashlib, importlib.util, json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];G=L.parent
E=L/'Automation/Evidence/ServiceTools598'
P=G/'Starship-Interior/artifacts/gameplay-art/ART-K01-03-service-tools-v1/candidate-p0'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'cpu.json').exists()
    handoff=P.parent/'handoff-main595-service-tools.json';h=read(handoff)
    assert sha(P/'SHA256SUMS.txt')==h['deliver']['sha256sums']=='63ae932936c994054d4b2109d92f2ea674e0fab52625d0a93c219582db8281f4'
    payload={}
    for row in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        digest,name=row.split(maxsplit=1);name=name.lstrip('*');p=(P/name).resolve()
        assert p.is_relative_to(P.resolve()) and sha(p)==digest,name
        payload[name]=digest
    assert set(payload)=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
    con=L/'Docs/ArtContracts/ART-K01-03-service-tools-main595.json';c=read(con);b=read(P/'binding.json')
    assert sha(con)==b['contract']['sha256'];assert all(v is False for v in h['flags'].values())
    parts={p['id']:p for p in c['parts'] if p['group']=='main'};assert len(parts)==12
    ship={p['id']:p for p in read(L/'SourceData/ship.json')['parts']}
    binds={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
    native={};mapping=[]
    for pid,p in parts.items():
        assert ship[pid]['matrix']==p['sourceTransform'] and ship[pid]['materials']==p['slots'] and ship[pid]['active'] and ship[pid]['visible']
        assert binds[pid]==p['binding'] and not binds[pid]['mechanism'] and not binds[pid]['collisionEnabled']
        assert sha(L/p['sourceFBX'])==p['sourceSHA256']
        rel='Content/'+p['nativeAsset'].removeprefix('/Game/')+'.uasset'
        assert sha(L/rel)==p['nativeSHA256']==b['parts'][pid]['nativeSHA256']
        native[pid]=dict(path=rel,sha256=sha(L/rel))
        for r in b['parts'][pid]['lods']:
            assert sha(P/r['file'])==r['sha256'];mapping.append(dict(partId=pid,lod=r['lod'],fbx=r['file'],triangles=r['triangles']))
    E.mkdir(parents=True,exist_ok=True);run=E/'author-check-input';assert not run.exists();(run/'data').mkdir(parents=True);(run/'fbx').mkdir()
    shutil.copy2(P/'reports/build-report.json',run/'data/build-report.json')
    for f in (P/'fbx').iterdir():
        if f.is_file():os.link(f,run/'fbx'/f.name)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2')
    with (E/'author-check.log').open('w',encoding='utf8') as log:
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(P/'source/tk_check.py'),str(G),str(run),str(E/'author-check.json')],env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    report=read(E/'author-check.json');assert proc.returncode==0 and report['pass'],report.get('failures')
    spec=importlib.util.spec_from_file_location('tools598_raw',P/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx);expected={}
    for r in mapping:
        m=raw.model_mesh(P/r['fbx'],Path(r['fbx']).stem);t=np.array(m['polygons']);k=r['partId']+'_'+str(r['lod'])
        expected[k+'_p']=np.array(m['vertices'])[t]*[100,-100,100]
        expected[k+'_n']=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
        uv=np.array(m['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1];expected[k+'_uv']=uv
        assert len(t)==r['triangles']
    for pid,p in parts.items():
        m=raw.model_mesh(L/p['sourceFBX'],pid);expected[pid+'_old_p']=np.array(m['vertices'])[np.array(m['polygons'])]*[100,-100,100]
    np.savez_compressed(E/'expected.npz',**expected)
    assert all(sha(P/n)==v for n,v in payload.items())
    write(E/'cpu.json',dict(passed=True,task='MAIN598',authorTask='MAIN595',package=dict(path=str(P),sha256=sha(P/'SHA256SUMS.txt'),files=len(payload)+1),payload=payload,contract=dict(path=str(con),sha256=sha(con)),parts=parts,mapping=mapping,native=native,triangles=report['triangles'],authorCheck=dict(path=str(E/'author-check.json'),sha256=sha(E/'author-check.json')),installed=False,unrealVerified=False,gpuVerified=False))
    print('MAIN595 frozen identity/current bindings and 36 FBX geometry checks passed. Native/visual pending.',flush=True)
if __name__=='__main__':main()
