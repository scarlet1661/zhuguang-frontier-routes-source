"""Reuse the frozen P3 geometry proof; only current identity/import is new."""
from pathlib import Path
import functools,hashlib,importlib.util,json,sys
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];G=L.parent
P=G/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1'
E=L/'Automation/Evidence/Controls602'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'cpu.json').exists()
    cp=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-reuse-main601.json';c=read(cp)
    assert sha(cp)=='60428cb3697d1d1d7abc7ca4ee77a41d8d1b2e5fb97c01904bc8718652a2bd04'
    old=read(L/'Automation/Evidence/CockpitBatches-20261028/receipt.json');root=P/'staging-p3';payload={}
    assert sha(root/'SHA256SUMS.txt')==c['packages']['staging-p3']['sumsSHA256']
    for row in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        digest,name=row.split(maxsplit=1);name=name.lstrip('*');f=(root/name).resolve()
        assert f.is_relative_to(root.resolve()) and sha(f)==digest and old['files']['staging-p3/'+name]==digest,name
        payload[name]=digest
    assert set(payload)=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file() and f.name!='SHA256SUMS.txt'}
    reuse=[]
    for name in ('cpu-review.json','native-buffer-review.json'):
        f=L/'Automation/Evidence/CockpitBatches-20261028'/name;assert read(f)['passed'];reuse.append(dict(path=str(f),sha256=sha(f),passed=True))
    mapping=[]
    for row in read(root/'manifest.json')['mapping']:
        r=dict(row);r['fbx']='staging-p3/'+r['fbx'];mapping.append(r)
    parts={p['id']:dict(p) for p in c['parts'] if p['group']=='P3_control_modules'}
    assert len(parts)==16 and len(mapping)==48
    ship={p['id']:p for p in read(L/'SourceData/ship.json')['parts']};binds={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']};native={}
    for pid,r in parts.items():
        assert ship[pid]['matrix']==r['sourceTransform'] and ship[pid]['materials']==r['slots']
        assert binds[pid]==r['currentRuntime'] and not binds[pid]['mechanism'] and not binds[pid]['collisionEnabled']
        rel='Content/'+r['nativeAsset'].removeprefix('/Game/')+'.uasset';assert sha(L/rel)==r['nativeSha256']==r['currentNativeSHA256']
        r['sourceFBX']='SourceData/FBX/'+r['fbx'];native[pid]=dict(path=rel,sha256=sha(L/rel))
    atlas=[]
    for suffix in ('BaseColor','Normal','ORM'):
        name='T_K01_EquipB_'+suffix+'.png';f=root/'textures'/name
        assert sha(f)==sha(P/'staging-p4/textures'/name)
        atlas.append(dict(name=name,source=str(f),sha256=sha(f),p4FileIdentical=True))
    spec=importlib.util.spec_from_file_location('raw602',P/'staging-p3/source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx);expected={}
    for r in mapping:
        m=raw.model_mesh(P/r['fbx'],Path(r['fbx']).stem);t=np.array(m['polygons']);k=r['partId']+'_'+str(r['lod'])
        expected[k+'_p']=np.array(m['vertices'])[t]*[100,-100,100]
        expected[k+'_n']=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
        uv=np.array(m['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1];expected[k+'_uv']=uv
        assert len(t)==r['triangles'] and m['materials']==['MI_K01_EquipB']
    for pid,r in parts.items():
        m=raw.model_mesh(L/r['sourceFBX'],pid);expected[pid+'_old_p']=np.array(m['vertices'])[np.array(m['polygons'])]*[100,-100,100]
    np.savez_compressed(E/'expected.npz',**expected)
    write(E/'cpu.json',dict(passed=True,task='MAIN602',package=dict(path=str(P),batch='staging-p3',sumsSHA256=sha(root/'SHA256SUMS.txt')),payload=payload,contract=dict(path=str(cp),sha256=sha(cp)),parts=parts,mapping=mapping,native=native,reusedChecks=reuse,atlas=atlas,protected=c['protected'],installed=False,unrealVerified=False,gpuVerified=False,limits=['P4 inserts remain independent backup, not in this import.','Current movement bindings and AO neighbors require MAIN601 mapping or equivalent owning-source review before release.','Original distance-LOD failure is not a passed dynamic transition test.']))
    write(E/'progress.json',dict(task='MAIN602',status='cpu-identity-passed',desktop=600,goalComplete=False,next='Private16-mesh import/reopen, current mapping, ordinary benefit gate.'))
    print('16 unchanged originals,48 frozen candidate LODs; original geometry proof reused; P3/P4 EquipB identical.')
if __name__=='__main__':main()
