"""Reuse accepted console geometry; check current identity and MAIN601 once."""
from pathlib import Path
import hashlib, importlib.util, json, sys
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];G=L.parent
P=G/'Starship-Interior/artifacts/gameplay-art'
E=L/'Automation/Evidence/Console603'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def ref(p):return dict(path=str(p),sha256=sha(p))

def main():
    assert not (E/'cpu.json').exists()
    author=P/'ART-FUT-DETAIL-02-cockpit-equipment-v1/integration-main601'
    sums=author/'SHA256SUMS.txt';files={}
    for line in sums.read_text('utf-8-sig').splitlines():
        h,n=line.split(maxsplit=1);f=(author/n).resolve();assert f.is_relative_to(author.resolve()) and sha(f)==h
        files[n]=h
    assert set(files)|{sums.name}=={p.relative_to(author).as_posix() for p in author.rglob('*') if p.is_file()}
    d=read(author/'replacement-map.json');contract=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-reuse-main601.json'
    assert sha(contract)=='60428cb3697d1d1d7abc7ca4ee77a41d8d1b2e5fb97c01904bc8718652a2bd04'
    manifest={r['id']:r for r in read(L/'SourceData/import-manifest.json')['parts']}
    binds={r['actor']:r for r in read(L/'SourceData/runtime-bindings.json')['actors']}
    old=read(L/'Automation/Evidence/Controls602/cpu.json');rows=[]
    for group,v in d['groups'].items():
        assert len(v['parts'])==({'P3':16,'P4':3}[group])
        for r in v['parts']:
            c=r['current'];pid=r['id'];assert sha(G/c['nativeFile'])==c['nativeFileSha256']
            assert all(binds[pid][k]==value for k,value in c['runtimeBinding'].items())
            assert not binds[pid]['mechanism'] and not binds[pid]['collisionEnabled']
            assert r['source']['originUeCm']==manifest[pid]['origin']
            for f in r['candidate']['lods']:
                p=G/f['fbx']
                if group=='P3':
                    relative=p.relative_to(P/'ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p3').as_posix()
                    assert old['payload'][relative]==f['sha256']
                else:assert sha(p)==f['sha256']
            rows.append(dict(group=group,id=pid,currentOriginalNativeSHA=c['nativeFileSha256']))
    accepted=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-main602-review.json'
    assert read(accepted)['installed']
    write(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-reuse-main601-review.json',dict(
        task='MAIN601',passed=True,kind='read-only integration map',package=ref(sums),payload=files,
        contract=ref(contract),parts=rows,acceptedP3=ref(accepted),
        decision='P3 mapping agrees with current owning-source/native/ordinary evidence in MAIN602; no author rework. P4 remains optional and uninstalled.',
        p4Concern=d['openItems'],p4Decision='Do not install or rebake solely to complete the list. Reconsider only if ordinary viewing shows a useful gain.',
        terminology='Current original native files in the author map are rollback sources; P3 actual runtime binding is already Inspection602, as explicitly noted by the handoff.',
        geometryRerun=False,authorGeneratorRun=False,personalSaveAccessed=False))
    shell=P/'ART-FUT-DETAIL-01-console-shell-v1-r3/staging'
    base=P/'ART-FUT-DETAIL-01-console-shell-v1/staging'
    prior=L/'Automation/Evidence/ConsoleR3-20261027/review.json';r=read(prior)
    assert r['cpuAccepted'] and r['nativeAccepted'] and sha(shell/'SHA256SUMS.txt')==r['delivery']['manifestSha256']
    # Immutable native/geometry evidence is reused. Read only the three runtime FBX and B atlas.
    runtime=[shell/'fbx/SM_ConsoleShell_B_LOD0.fbx',shell/'fbx/SM_ConsoleShell_B_LOD1.fbx',base/'fbx/SM_ConsoleShell_B_LOD2.fbx']
    inventories={}
    for root in (shell,base):
        inventories[root]={n.lstrip('*'):h for h,n in (line.split(maxsplit=1) for line in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines())}
    textures=[base/'textures'/('T_ConsoleShell_B_'+s+'.png') for s in ('BaseColor','Normal','ORM')]
    for f in runtime+textures:
        root=shell if f.is_relative_to(shell) else base
        assert sha(f)==inventories[root][f.relative_to(root).as_posix()]
    parser=P/'ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p3/source/fbx_raw.py'
    spec=importlib.util.spec_from_file_location('raw603',parser);raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    expected={};mapping=[];pid='part_00076'
    for i,f in enumerate(runtime):
        m=raw.model_mesh(f,f.stem);t=np.array(m['polygons']);k=pid+'_'+str(i)
        assert len(t)==[1114,732,112][i]
        expected[k+'_p']=np.array(m['vertices'])[t]*[100,-100,100]
        expected[k+'_n']=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
        uv=np.array(m['uvs']['UVMap']).reshape(-1,3,2);uv[:,:,1]=1-uv[:,:,1];expected[k+'_uv']=uv
        mapping.append(dict(partId=pid,lod=i,fbx=f.relative_to(P).as_posix(),sha256=sha(f),triangles=len(t),materialSlots=m['materials']))
    source=manifest[pid];assert source['origin']==[0,0,0] and source['triangles']==112 and source['slots']==['mat_0005']
    m=raw.model_mesh(L/'SourceData/FBX'/source['fbx'],pid)
    expected[pid+'_old_p']=np.array(m['vertices'])[np.array(m['polygons'])]*[100,-100,100]
    native=L/'Content/Wayfarer/Meshes/batch_000_part_00076.uasset'
    assert not binds[pid]['mechanism'] and not binds[pid]['collisionEnabled']
    assert all(len(x['materialSlots'])==1 and x['materialSlots']==mapping[0]['materialSlots'] for x in mapping)
    E.mkdir(parents=True,exist_ok=True);np.savez_compressed(E/'expected.npz',**expected)
    write(E/'cpu.json',dict(passed=True,task='MAIN603',package=dict(path=str(P)),
        parts={pid:dict(source,nativeAsset='/Game/Wayfarer/Meshes/batch_000_part_00076',currentNativeSHA256=sha(native))},
        mapping=mapping,atlas=[ref(p) for p in textures],oldGeometryEvidence=ref(prior),
        nativeProof=ref(L/'Automation/Evidence/ConsoleR3-20261027/native-face-diff.json'),
        oldShadowFix=ref(L/'Automation/Evidence/CockpitShadow-20261027/review.json'),
        scope='One main console shell only. Display/control parts600/602, pads and return shells stay installed/original. Same lighting, exposure, collision, text, silhouette and support planes.',
        materialSlot=mapping[0]['materialSlots'][0],installed=False,gpuVerified=False))
    write(E/'progress.json',dict(task='MAIN603',status='identity-passed',desktop=602,goalComplete=False,
        next='Private native import/reopen, then two ordinary representative views at720; continue1080 only if visibly better. No re-run of old geometry/LOD or rejected lighting variants.'))
    print('MAIN601 frozen map accepted; MAIN603 one-shell 1114/732/112 and B atlas identity verified.')
if __name__=='__main__':main()
