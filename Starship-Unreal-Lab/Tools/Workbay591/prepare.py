"""Check frozen P2 identity, current bindings, and exact reflection of accepted P1."""
import functools,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Workbay591'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p2'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'cpu.json').exists()
    contract=L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json';c=read(contract);m=read(P/'manifest.json')
    receipt=L/'Automation/Evidence/EngineerRules-20261028/claude-final-receipts.json'
    old=next(r for r in read(receipt)['packages'] if r['package']=='staging-p2')
    assert sha(P/'SHA256SUMS.txt')==old['manifestSha256'] and sha(contract)==m['contract']['sha256']
    for n,d in old['payload'].items():
        p=(P/n).resolve();assert p.is_relative_to(P.resolve()) and sha(p)==d,n
    prior=L/'Automation/Evidence/Workbay589';p1=read(prior/'cpu.json');p1src=Path(p1['package']['path'])
    assert read(prior/'native-verification.json')['passed'] and read(prior/'normal-r2-capture/acceptance-verified.json')['passed']
    for n,d in m['atlas']['sha256'].items():assert sha(P/n)==sha(p1src/n)==d,n
    parts={p['id']:p for p in c['referenceParts'] if p['group']=='P2_starboard_service_cabinet'};assert len(parts)==21
    source={p['id']:p for p in read(L/'SourceData/ship.json')['parts']}
    binding={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']};dynamic=read(L/'SourceData/runtime-cabin-bindings.json')['items'];native={}
    for pid,p in parts.items():
        s=source[pid];assert s['matrix']==p['sourceTransform'] and s['materials']==p['slots'] and s['active'] and s['visible']
        assert binding[pid]==p['binding'] and all(d.get('id')!=pid for d in dynamic)
        n='Content/'+p['nativeAsset'].removeprefix('/Game/')+'.uasset';native[pid]=dict(path=n,sha256=sha(L/n),oldSHA=p['nativeSha256'])
    for f in {p['fbx'] for p in parts.values()}:
        n='SourceData/FBX/'+f;assert sha(L/n)==c['sourceHashes'][n]
    spec=importlib.util.spec_from_file_location('raw591',P/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx)
    expected={};mirror=[];p1arrays=np.load(prior/'expected.npz');pairs=read(P/'data/uv-mirror-report.json')['parts']
    for r in m['mapping']:
        mesh=raw.model_mesh(P/r['fbx'],Path(r['fbx']).stem);pid=r['partId'];lod=r['lod'];key=pid+'_'+str(lod)
        expected[key+'_p']=np.array(mesh['vertices'])[np.array(mesh['polygons'])]*[100,-100,100]
        expected[key+'_n']=np.array(next(iter(mesh['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
        uv=np.array(mesh['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1];expected[key+'_uv']=uv
        src=pairs[pid]['LOD'+str(lod)]['p1Part']+'_'+str(lod)
        errors={name:float(np.max(abs(expected[key+'_'+name]-p1arrays[src+'_'+name][:,::-1]*factor))) for name,factor in [('p',[1,-1,1]),('n',[1,-1,1]),('uv',[1,1])]}
        assert errors['p']<.001 and errors['n']<.0002 and errors['uv']<1e-6,(key,errors)
        assert len(expected[key+'_p'])==r['triangles'];mirror.append(dict(part=pid,lod=lod,source=src,errors=errors))
    for pid,p in parts.items():
        mesh=raw.model_mesh(L/'SourceData/FBX'/p['fbx'],pid);expected[pid+'_old_p']=np.array(mesh['vertices'])[np.array(mesh['polygons'])]*[100,-100,100]
    E.mkdir(parents=True,exist_ok=True);np.savez_compressed(E/'expected.npz',**expected)
    write(E/'cpu.json',dict(passed=True,task='MAIN591',scope='Existing frozen P2 starboard cabinet, 21 static parts',package=dict(path=str(P),sha256=old['manifestSha256'],files=len(old['payload'])),contract=dict(path=str(contract),sha256=sha(contract)),reusedCPU=dict(path=str(prior/'cpu.json'),sha256=sha(prior/'cpu.json'),basis='Exact reflected triangle corners and UV; accepted P1 source bounds/winding/closed shapes retained. Current P2 contacts and native data checked separately.'),mirror=mirror,parts=parts,mapping=m['mapping'],native=native,triangles=m['triangles']['byLod'],sourceGeometryUnchanged=True,activeAndStatic=True,material='Reuse installed WorkbayA textures. Private parent AO=1 because P1 environment bake is not valid on P2.',installed=False,unrealVerified=False,gpuVerified=False))
    print('P2 frozen identity and 63 LOD reflection/UV comparisons passed; 21 live bindings compatible.')
if __name__=='__main__':main()
