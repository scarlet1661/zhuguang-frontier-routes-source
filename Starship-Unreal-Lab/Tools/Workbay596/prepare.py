"""Reuse the frozen MAIN210 CPU review; check only current compatibility."""
import functools, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L/'Automation/Evidence/Workbay596'
P = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())

def main():
    assert not (E/'cpu.json').exists()
    contract = L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json'
    c=read(contract); m=read(P/'manifest.json')
    receipt=L/'Automation/Evidence/EngineerRules-20261028/claude-final-receipts.json'
    old=next(r for r in read(receipt)['packages'] if r['package']=='staging-p4'); cpu=L/'Automation/Evidence/EngineerRules-20261028/claude-geometry-review.json'
    assert read(cpu)['passed'] and sha(contract)==m['contract']['sha256']
    assert sha(P/'SHA256SUMS.txt')==old['manifestSha256']
    for name,digest in old['payload'].items():
        p=(P/name).resolve();assert p.is_relative_to(P.resolve()) and sha(p)==digest,name
    parts={p['id']:p for p in c['referenceParts'] if p['group']=='P4_cargo_cold_unit_and_upper_pipe_fittings'}
    assert len(parts)==24
    source={p['id']:p for p in read(L/'SourceData/ship.json')['parts']}
    bindings={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
    dynamic=read(L/'SourceData/runtime-cabin-bindings.json')['items']
    native={}
    for pid,p in parts.items():
        assert source[pid]['matrix']==p['sourceTransform'] and source[pid]['materials']==p['slots']
        assert source[pid]['active'] and source[pid]['visible']
        assert bindings[pid]==p['binding'],pid
        assert all(d.get('id')!=pid for d in dynamic),pid
        native_path='Content/'+p['nativeAsset'].removeprefix('/Game/')+'.uasset'
        native[pid]=dict(path=native_path,sha256=sha(L/native_path),oldSHA=p['nativeSha256'])
    for f in {p['fbx'] for p in parts.values()}:
        rel='SourceData/FBX/'+f;assert sha(L/rel)==c['sourceHashes'][rel],rel
    spec=importlib.util.spec_from_file_location('workbay596_raw',P/'source/fbx_raw.py')
    raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx)
    E.mkdir(parents=True,exist_ok=True)
    expected={}
    for r in m['mapping']:
        mesh=raw.model_mesh(P/r['fbx'],Path(r['fbx']).stem)
        v=np.array(mesh['vertices']);t=np.array(mesh['polygons']);n=np.array(next(iter(mesh['normals'].values())))
        key=r['partId']+'_'+str(r['lod'])
        expected[key+'_p']=v[t]*[100,-100,100]
        expected[key+'_n']=n.reshape(-1,3,3)*[1,-1,1]
        uv=np.array(mesh['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1]
        expected[key+'_uv']=uv
        assert len(t)==r['triangles']
    for pid,p in parts.items():
        mesh=raw.model_mesh(L/'SourceData/FBX'/p['fbx'],pid)
        expected[pid+'_old_p']=np.array(mesh['vertices'])[np.array(mesh['polygons'])]*[100,-100,100]
    np.savez_compressed(E/'expected.npz',**expected)
    write(E/'cpu.json',dict(passed=True,task='MAIN596',scope='DETAIL03 P4 existing 24-part cargo cold unit and pipe fitting sample only',
        package=dict(path=str(P),sha256=old['manifestSha256'],files=len(old['payload'])),
        reusedCPU=dict(path=str(cpu),sha256=sha(cpu),checks=len(read(cpu)['checks'])),
        contract=dict(path=str(contract),sha256=sha(contract)),parts=parts,mapping=m['mapping'],
        native=native,sourceGeometryUnchanged=True,activeAndStatic=True,triangles=m['triangles']['byLod'],
        nativeSerializationChanged=sum(v['sha256']!=v['oldSHA'] for v in native.values()),
        pending=['Native geometry identity against original FBX; three LODs, material, normals and reopen',
                 'Independent contact delta', 'Ordinary same-camera benefit; no installation before acceptance'],
        installed=False,unrealVerified=False,gpuVerified=False))
    print('Frozen P4 and prior geometry evidence verified; 24 current source bindings compatible. Actual native shape/current overlays still require verification.')

if __name__=='__main__':main()
