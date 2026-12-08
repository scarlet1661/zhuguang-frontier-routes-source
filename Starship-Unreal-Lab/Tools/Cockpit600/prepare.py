"""Reuse frozen MAIN203/206 checks; prepare only current native compatibility work."""
from pathlib import Path
import functools, hashlib, importlib.util, json, sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];G=L.parent
P=G/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1'
E=L/'Automation/Evidence/Cockpit600'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'cpu.json').exists()
    cp=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-reuse-main599.json';c=read(cp)
    assert sha(cp)=='0c74824d3a4d9f303c49a5253997fa131176cf644327f17aaa911f769d0db982'
    payload={};mapping=[];reuse=[]
    old1=read(L/'Automation/Evidence/CockpitP1-20261027/receipt.json')
    old2=read(L/'Automation/Evidence/CockpitBatches-20261028/receipt.json')
    for batch in ('staging-p1','staging-p2','staging-p1-notes-r1'):
        root=P/batch;assert sha(root/'SHA256SUMS.txt')==c['packages'][batch]['sumsSHA256']
        listed={}
        for row in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
            digest,name=row.split(maxsplit=1);name=name.lstrip('*');p=(root/name).resolve()
            assert p.is_relative_to(root.resolve()) and sha(p)==digest,name
            listed[name]=digest;payload[batch+'/'+name]=digest
            if batch=='staging-p1':assert old1['files'][name]==digest
            if batch=='staging-p2':assert old2['files'][batch+'/'+name]==digest
        assert set(listed)=={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
        if batch.endswith('r1'):continue
        for row in read(root/'manifest.json')['mapping']:
            r=dict(row);r['fbx']=batch+'/'+r['fbx'];mapping.append(r)
    for name in ('CockpitP1-20261027/cpu-review.json','CockpitP1-20261027/native-buffer-review.json','CockpitGreybox-20261027/p1-notes-review.json','CockpitBatches-20261028/cpu-review.json','CockpitBatches-20261028/native-buffer-review.json'):
        p=L/'Automation/Evidence'/name;j=read(p);assert j['passed'],name
        reuse.append(dict(path=str(p),sha256=sha(p),passed=True))
    atlas=[]
    for name in ('BaseColor','Normal','ORM'):
        f='T_K01_EquipA_'+name+'.png';a=np.asarray(Image.open(P/'staging-p1/textures'/f));b=np.asarray(Image.open(P/'staging-p2/textures'/f))
        assert a.shape==b.shape==(2048,2048,3) and np.array_equal(a[:,:1024],b[:,:1024])
        atlas.append(dict(name=f,source=str(P/'staging-p2/textures'/f),sha256=sha(P/'staging-p2/textures'/f),p1HalfIdentical=True))
    parts={r['id']:r for r in c['parts']};ship={r['id']:r for r in read(L/'SourceData/ship.json')['parts']};binds={r['actor']:r for r in read(L/'SourceData/runtime-bindings.json')['actors']}
    assert len(parts)==18 and len(mapping)==54
    native={}
    for pid,r in parts.items():
        assert ship[pid]['matrix']==r['sourceTransform'] and ship[pid]['materials']==r['slots']
        assert binds[pid]==r['currentRuntime'] and not binds[pid]['mechanism'] and not binds[pid]['collisionEnabled']
        rel='Content/'+r['nativeAsset'].removeprefix('/Game/')+'.uasset';assert sha(L/rel)==r['currentNativeSHA256']==r['nativeSha256']
        r['sourceFBX']='SourceData/FBX/'+r['fbx'];native[pid]=dict(path=rel,sha256=sha(L/rel))
    spec=importlib.util.spec_from_file_location('raw600',P/'staging-p1/source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx);expected={}
    for r in mapping:
        m=raw.model_mesh(P/r['fbx'],Path(r['fbx']).stem);t=np.array(m['polygons']);k=r['partId']+'_'+str(r['lod'])
        expected[k+'_p']=np.array(m['vertices'])[t]*[100,-100,100]
        expected[k+'_n']=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
        uv=np.array(m['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1];expected[k+'_uv']=uv
        assert len(t)==r['triangles'] and m['materials']==['MI_K01_EquipA']
    for pid,r in parts.items():
        m=raw.model_mesh(L/r['sourceFBX'],pid);expected[pid+'_old_p']=np.array(m['vertices'])[np.array(m['polygons'])]*[100,-100,100]
    E.mkdir(parents=True,exist_ok=True);np.savez_compressed(E/'expected.npz',**expected)
    write(E/'cpu.json',dict(passed=True,task='MAIN600',package=dict(path=str(P)),payload=payload,contract=dict(path=str(cp),sha256=sha(cp)),parts=parts,mapping=mapping,native=native,reusedChecks=reuse,atlas=atlas,protected=c['protected'],installed=False,unrealVerified=False,gpuVerified=False,limits=['Old native host assets were cleaned; new asset path and persisted LOD chain require native import/reopen.','MAIN206 automatic 4m/8m distance policy failed; do not claim it passed or reuse that policy.','MAIN599 current neighbor/AO map pending; no release before resolved.']))
    print('18 unchanged source bindings; 54 frozen FBX reuse proven; P2 atlas preserves P1 half exactly. Native import pending.')
if __name__=='__main__':main()
