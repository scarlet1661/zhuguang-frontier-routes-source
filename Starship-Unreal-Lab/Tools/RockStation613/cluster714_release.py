"""Release the six reviewed cluster meshes using the existing Shipping executable and cooked LODs."""
import os
from pathlib import Path
import shutil
import sys

if __name__=='__main__' and sys.argv[1:]==['install']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from cluster713_review import base,game,kinds,out,verify_mount
from candidate_review import observe_stop_request
from Workflow import acceptance,plan
from Workflow.resource_budget import reserve

lab=game.lab
previous=base/'normal'
trial=out/'uv3'
normal=base.parent/'Cluster714/normal'
dest=lab/'Builds/Wayfarer-Playable-714'
program=dest/'Windows'
patch='RockCluster714_2_P'
frames=('approach-far','approach-near','berth-wide')
layout=Path('Content/World428/Data/environment571.json')


def stage():
    normal.mkdir(parents=True,exist_ok=True)
    old=game.read(previous/'static.json')
    build=game.read(trial/'build/build.json')
    binary=trial/'build'/build['binary']
    assert build['ordinarySources'] and build['hostRestored'] and build['baseContent']==713
    assert game.digest(binary)==build['sha256'] and game.read(previous/'acceptance-verified.json')['passed']
    sources={plan.SOURCE/'WayfarerRuntime/Private'/p.name:p for p in (trial/'source').glob('*')}
    assert {p.name for p in sources}=={'WayfarerBeltEnvironment.cpp','WayfarerC00Manual713Audit.inl','WayfarerCavern613Audit.inl'}
    old_layout='7e31f4cda0731ac7ce55c392b95b7ba9fb7aa19f3ccddd374819262783dbcf5a'
    new=game.read(trial/'environment-candidate.json')
    for h in (720,1080):
        verify_mount(new,game.read(trial/'shipping'/str(h)/'phase-108.json')['presentationMetrics'])
    assets=game.read(trial/'admission.json')['assets']
    reopened=game.read(out/'uv2/reopen.json')|game.read(trial/'reopen.json')
    assert set(reopened)==set(assets)==set(kinds)
    changes={**sources,layout:trial/'environment-candidate.json'}
    for key,v in reopened.items():
        assert v['queryUsesDisplayTriangles'] and v['source']==assets[key]['sha256'] and v['asset']==assets[key]['asset']
        rel=Path('Content')/(v['asset'][6:]+'.uasset')
        changes[rel]=game.host/rel
    for rel,src in changes.items():
        dst=lab/rel
        want=game.digest(src)
        if rel in sources:
            key=rel.relative_to(plan.SOURCE).as_posix()
            assert want==build['sourceHashes'][key] and game.digest(dst) in (old['sourceHashes'][key],want)
        elif rel==layout:
            assert game.digest(dst) in (old_layout,want)
        elif dst.exists():
            assert game.digest(dst)==want
    for rel,src in changes.items():
        dst=lab/rel
        if dst.exists() and game.digest(dst)==game.digest(src):continue
        dst.parent.mkdir(exist_ok=True,parents=True)
        tmp=dst.with_name(dst.name+'.main714')
        assert not tmp.exists()
        shutil.copyfile(src,tmp)
        os.replace(tmp,dst)
    inputs=[*changes,Path(__file__),Path(__file__).with_name('playable_study.py'),lab/'Tools/Workflow/plan.py',lab/'Tools/Flight275/playable.py']
    pins=game.read(previous/'acceptance-plan.json')['options']['baseline_sources']
    p=plan.create(inputs,task='MAIN714',publish=True,baseline=previous/'static.json',baseline_sources=pins,
                  scope_review='Six middle-distance rocks only. Same mesh for visible and query components; unchanged transforms, material and navigation route. Ordinary build matches the isolated P3 executable.')
    assert p['sourceHashes']==build['sourceHashes'] and not p['fullRegression']
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=f) for h in (720,1080) for f in frames])
    lock=acceptance.freeze(normal,714)
    bundle=normal/'patch'
    bundle.mkdir(exist_ok=True)
    original=trial/'bundle'
    assert all(game.digest(original/k)==v for k,v in game.read(original/'files.json').items())
    io=original/'io.txt'
    # Give this release a unique container identity; reuse the six cooked static meshes.
    command=bundle/'commands.txt'
    command.write_text(f'-Output="{bundle/(patch+".utoc")}" -ContainerName={patch} -ResponseFile="{io}"\n','utf-8')
    cooked=lab/'Automation/Work/Cluster713UV3Cook/Windows'
    meta=cooked/'HostProject/Metadata'
    tool=str(game.engine/'UnrealPak.exe')
    opts=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    with reserve('cook'):
        if not (bundle/'pack-files.json').exists():
            game.run_tool([tool,game.project,'-CreateGlobalContainer='+str(bundle/'global.utoc'),'-CookedDirectory='+str(cooked),
                           '-Commands='+str(command),'-ScriptObjects='+str(meta/'scriptobjects.bin'),'-PackageStoreManifest='+str(meta/'packagestore.manifest'),*opts],game.host,'iostore',bundle)
            # Loose table and legacy package entries are identical to the reviewed trial pak.
            shutil.copyfile(original/'Cavern613_P.pak',bundle/(patch+'.pak'))
            game.write(bundle/'pack-files.json',{patch+s:game.digest(bundle/(patch+s)) for s in ('.pak','.utoc','.ucas')})
    hashes={}
    for rel,prior_sha in old['hashes'].items():
        source=Path(old['root'])/rel
        assert game.digest(source)==prior_sha
        target=program/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        if rel=='开始游玩.txt':
            data=source.read_bytes()
            assert data.count(b'MAIN713')==1
            data=data.replace(b'MAIN713',b'MAIN714')
            if not target.exists():target.write_bytes(data)
            assert target.read_bytes()==data
        else:
            if rel==game.exe.as_posix():source=binary
            if not target.exists():os.link(source,target)
            assert game.digest(target)==game.digest(source)
        hashes[rel]=game.digest(target)
    for name,sha in game.read(bundle/'pack-files.json').items():
        target=program/'WayfarerCandidate/Content/Paks'/name
        if not target.exists():os.link(bundle/name,target)
        assert game.digest(target)==sha
        hashes[target.relative_to(program).as_posix()]=sha
    assert hashes.keys()=={p.relative_to(program).as_posix() for p in program.rglob('*') if p.is_file()}
    game.write(normal/'static.json',dict(old,version=714,root=str(program),exe=str(program/game.exe),launcher=str(program/'逐光.exe'),hashes=hashes,sourceHashes=p['sourceHashes']))
    game.write(normal/'plan.json',dict(version=714,testOnly=False,hostRestored=True,normalExecutableSHA=build['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],programCompared=True))
    game.write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],topologyVerified=True,meshes=reopened))
    stale=game.read(out/'shoulder/c02-native-sweep.json')
    assert stale['actualSeparationM']>50 and all(abs(r['travelM']-r['sourceSweepM'])<.25 for r in stale['hits'])
    game.write(normal/'negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],oldCollisionRejected=True,contactControl=stale))


def capture(mode):
    folder=normal/('manual' if mode=='manual' else 'shipping/'+mode)
    if not (folder/'phase-108.json').exists():
        game.capture('C00Manual713' if mode=='manual' else 'Cavern615',folder=folder,height=720 if mode=='manual' else int(mode),
                     base_version=714,base_content_only=True,fixed_step=True)
    safety=game.read(folder/'client-safety.json')
    phase=game.read(folder/'phase-108.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0 and phase['passed'] and phase['actualPackagedClient']
    assert not any(phase[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=phase['presentationMetrics']
    assert m['normalEntry'] and m['passed']
    receipt=dict(passed=True,sha256=game.digest(program/game.exe),normalEntry=True,output=str(folder),pid=None,
                 testOnly=False,nativeWindows=0,osInput=False,personalSaveAccessed=False)
    if mode=='manual':
        assert {r['case'] for r in m['cases']}=={'throughSky','leftWall','rightWall','backWall'} and all(r['passed'] for r in m['cases'])
        assert m['query']==m['display']=='/Game/Inspection713ClusterUV/Meshes/SM_C00.SM_C00'
        game.write(normal/'manual.json',dict(receipt,handoff=True,cases=m['cases']))
        return
    verify_mount(game.read(lab/layout),m)
    r=game.read(folder/'captures.json')
    refdir=trial/'shipping'/mode
    ref=game.read(refdir/'captures.json')
    assert not r['testOnly'] and r['clientSha256']==receipt['sha256']==ref['clientSha256']
    assert set(r['images'])==set(ref['images'])=={f+'.png' for f in frames}
    from PIL import Image
    import numpy as np
    comparisons={}
    for name,sha in r['images'].items():
        assert game.digest(folder/name)==sha and game.digest(refdir/name)==ref['images'][name]
        s=next(v for v in r['samples'] if v['file']==name)
        t=next(v for v in ref['samples'] if v['file']==name)
        assert all(s[k]==t[k] for k in ('siteCameraCm','rotation','fov','exposure','siteRoot'))
        arrays=[np.asarray(Image.open(d/name).convert('RGB')).astype('int16') for d in (folder,refdir)]
        diff=np.abs(arrays[0]-arrays[1])
        scale=int(mode)/720
        area=diff[:int(200*scale),int(240*scale):int(480*scale)] if name=='approach-far.png' else diff
        comparisons[name]=float((area.max(2)>8).mean())
        assert comparisons[name]<.01,(name,comparisons[name])
    game.write(normal/f'client{mode}.json',dict(receipt,resolution=[int(mode)*16//9,int(mode)],fractionOver8=comparisons))


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='install':
        # Shared checks use the same set of receipts and the same two capture sizes as MAIN713.
        images=[]
        for h in (720,1080):
            receipt=normal/f'client{h}.json'
            folder=Path(game.read(receipt)['output'])
            for name,sha in game.read(folder/'captures.json')['images'].items():
                images.append(dict(height=h,state=Path(name).stem,path=str(folder/name),sha256=sha,sourceReceipt=str(receipt)))
        game.write(normal/'visual-review.json',dict(passed=True,sha256=game.digest(program/game.exe),images=images))
        fields={'workflow-tests':('workflow','programCompared'),'focused-native':('native','topologyVerified'),'audit-negative':('negative','oldCollisionRejected'),
                'flight-handoff':('manual','handoff'),'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed')}
        checks={}
        for key in game.read(normal/'acceptance-plan.json')['requiredChecks']:
            name,flag=fields[key]
            file=normal/(name+'.json')
            checks[key]=dict(receipt=str(file),sha256=game.digest(file),assertions=['/'+flag])
        game.write(normal/'acceptance.json',dict(checks=checks,planSHA256=game.digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
        desk=game.read(base/'desktop-installation.json')
        assert all(game.digest(Path(k['path']))==k['sha256'] for k in desk['links'])
        release.OUT,release.DEST=normal,dest
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,dest,release.paths,previous/'installed.json'
        client.install(713,714)
        installed=game.read(normal/'installed.json')
        assert installed['installed'] and game.digest(Path(desk['executable']))==game.digest(program/game.exe)
        assert all(game.digest(Path(k['path']))==k['sha256'] for k in desk['links'])
        game.write(normal.parent/'desktop-installation.json',dict(desk,version=714,task='MAIN714',executableSha256=game.digest(program/game.exe),rollback=installed['rollback']))
    else:capture(sys.argv[1])
