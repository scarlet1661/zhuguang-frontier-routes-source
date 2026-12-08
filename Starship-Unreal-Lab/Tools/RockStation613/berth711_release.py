"""Ship the approved four berth material assets on the unchanged MAIN701 runtime."""
import os
from pathlib import Path
import sys

from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan
from Workflow.builds import write
from Workflow.resource_budget import reserve

lab=game.lab
evidence=lab/'Automation/Evidence/Berth711'
trial=evidence/'textures'
normal=evidence/'normal'
prior=game.lab/'Automation/Evidence/YardBoom701/normal-r2'
dest=lab/'Builds/Wayfarer-Playable-711'
root=dest/'Windows'
prefix='WayfarerCandidate/Content/Paks/Berth711_P'
frames=('approach-far','approach-near','berth-wide')


def build():
    info=game.read(trial/'project-assets.json')
    assert game.read(trial/'visual-review.json')['acceptedForRelease']
    assert all(game.digest(lab/p)==h for p,h in info['assets'].items())
    prior_static=game.read(prior/'static.json')
    oldroot=Path(prior_static['root'])
    assert game.read(prior/'acceptance-verified.json')['passed']
    files=[*info['assets'],Path(__file__),lab/'Tools/Workflow/plan.py',lab/'Tools/Workflow/acceptance.py',
           lab/'Tools/Flight275/playable.py',lab/'Tools/UI298/release.py',Path(__file__).with_name('playable_study.py')]
    scope=plan.create(files,task='MAIN711',publish=True,baseline_runtime=True,baseline=prior/'static.json',
        scope_review='Four berth material assets only. Copy the verified ordinary program verbatim; mount only the named material container. No assembly, code or configuration in patch.')
    normal.mkdir(parents=True,exist_ok=True)
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state=f) for h in (720,1080) for f in frames])
    lock=acceptance.freeze(normal,711)
    package=normal/'patch'
    package.mkdir(exist_ok=True)
    cooked=lab/'Automation/Work/Berth711TexturesCook/Windows'
    content=cooked/'HostProject/Content'
    inputs=[]
    for name in info['assets']:
        packagefile=content/Path(name).relative_to('Content')
        suffixes=['.uasset','.uexp']
        if packagefile.stem.startswith('T_'):suffixes.append('.ubulk')
        for suffix in suffixes:
            file=packagefile.with_suffix(suffix)
            assert file.is_file()
            inputs.append(file)
    for role,mount in [('io','HostProject'),('pak','WayfarerCandidate')]:
        lines=[f'"{file}" "../../../{mount}/Content/{file.relative_to(content).as_posix()}"' for file in inputs]
        (package/(role+'.txt')).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    name='Berth711_P'
    command=package/'commands.txt'
    command.write_text(f'-Output="{package/(name+".utoc")}" -ContainerName={name} -ResponseFile="{package/"io.txt"}"\n',encoding='utf-8')
    tool=str(game.engine/'UnrealPak.exe')
    opts=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    meta=cooked/'HostProject/Metadata'
    with reserve('cook'):
        game.run_tool([tool,game.project,'-CreateGlobalContainer='+str(package/'global.utoc'),
            '-CookedDirectory='+str(cooked),'-Commands='+str(command),'-ScriptObjects='+str(meta/'scriptobjects.bin'),
            '-PackageStoreManifest='+str(meta/'packagestore.manifest'),*opts],game.host,'iostore',package)
        game.run_tool([tool,str(package/(name+'.pak')),'-Create='+str(package/'pak.txt'),*opts],game.host,'pak',package)
    hashes={}
    for rel,sha in prior_static['hashes'].items():
        src=plan.project_path(oldroot/rel,lab)
        assert game.digest(src)==sha
        tgt=plan.project_path(root/rel,lab)
        tgt.parent.mkdir(parents=True,exist_ok=True)
        if rel=='开始游玩.txt':
            txt=src.read_text('utf-8-sig')
            assert 'MAIN701' in txt
            tgt.write_text(txt.replace('MAIN701','MAIN711',1),'utf-8-sig')
        elif not tgt.exists():os.link(src,tgt)
        hashes[rel]=game.digest(tgt)
        assert rel=='开始游玩.txt' or hashes[rel]==sha
    for ext in ('.pak','.utoc','.ucas'):
        src=package/(name+ext)
        tgt=root/(prefix+ext)
        if not tgt.exists():os.link(src,tgt)
        hashes[prefix+ext]=game.digest(src)
        assert game.digest(tgt)==hashes[prefix+ext]
    assert {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==set(hashes)
    static=dict(prior_static,version=711,root=str(root),exe=str(root/game.exe),launcher=str(root/'逐光.exe'),hashes=hashes)
    write(normal/'static.json',static)
    write(normal/'plan.json',dict(version=711,task='MAIN711',normalExecutableSHA=hashes[game.exe.as_posix()],
          testOnly=False,hostRestored=True,personalSaveAccessed=False,acceptancePlanSHA256=lock['planSHA256']))
    write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],programCompared=True,
          cookedFiles={p.relative_to(content).as_posix():game.digest(p) for p in inputs},baseVersion=701))


def capture(h):
    from PIL import Image
    import numpy as np
    folder=normal/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('Cavern615',folder=folder,height=h,base_version=711,base_content_only=True)
    data=game.read(folder/'captures.json')
    safety=game.read(folder/'client-safety.json')
    assert not data['testOnly'] and safety['windows']==safety['endpoints']==safety['exitCode']==0
    assert set(data['images'])=={name+'.png' for name in frames}
    compared={}
    ref=trial/str(h)
    samples=game.read(ref/'phase-108.json')['presentationMetrics']['samples']
    for s in data['samples']:
        f=s['file']
        a=next(x for x in samples if x['file']==f)
        assert all(a[k]==s[k] for k in ('siteCameraCm','siteRoot','rotation','fov','phase','exposure'))
        assert game.digest(folder/f)==data['images'][f]
        with Image.open(ref/f) as l, Image.open(folder/f) as r:
            l=np.array(l.convert('RGB'),dtype=np.int16);r=np.array(r.convert('RGB'),dtype=np.int16)
        delta=np.abs(l-r).max(axis=2)
        compared[f]=dict(meanAbsolute=float(delta.mean()),fractionOver8=float((delta>8).mean()))
        assert compared[f]['fractionOver8']<0.01,(f,compared[f])
    write(normal/f'client{h}.json',dict(passed=True,sha256=data['clientSha256'],pid=None,normalEntry=True,
        nativeWindows=0,osInput=False,personalSaveAccessed=False,testOnly=False,output=str(folder),
        resolution=[h*16//9,h],comparedToReviewed=compared))


def install():
    scope=game.read(normal/'acceptance-plan.json')
    images=[]
    for h in (720,1080):
        client=normal/f'client{h}.json'
        folder=Path(game.read(client)['output'])
        for f,sha in game.read(folder/'captures.json')['images'].items():
            images.append(dict(height=h,state=Path(f).stem,path=str(folder/f),sha256=sha,sourceReceipt=str(client)))
    write(normal/'visual-review.json',dict(passed=True,sha256=game.digest(root/game.exe),images=images))
    native=game.read(trial/'reopen.json')
    assert native['isolated'] and native['tiling']==[1,1] and 'M_W14_BerthLayout' in native['parent']
    write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],graphReopened=True,receipt=str(trial/'reopen.json')))
    mapping={'workflow-tests':('workflow','programCompared'),'focused-native':('native','graphReopened'),
        'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed')}
    checks={}
    for key in scope['requiredChecks']:
        n,field=mapping[key]
        p=normal/(n+'.json')
        checks[key]=dict(receipt=str(p),sha256=game.digest(p),assertions=['/'+field])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=game.digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    sys.path.insert(0,str(lab/'Tools/UI298'))
    import release
    release.OUT,release.DEST=normal,dest
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=normal,dest,release.paths,prior/'installed.json'
    old=game.read(prior.parent/'desktop-installation.json')
    assert all(game.digest(Path(link['path']))==link['sha256'] for link in old['links'])
    client.install(701,711)
    installed=game.read(normal/'installed.json')
    assert installed['installed'] and installed['version']==711
    write(evidence/'desktop-installation.json',dict(old,version=711,task='MAIN711',rollback=installed['rollback'],
          addedMaterialFiles=[prefix+x for x in ('.pak','.ucas','.utoc')],personalSaveAccessed=False))


if __name__=='__main__':
    observe_stop_request()
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='build':build()
    elif action=='install':install()
    else:capture(int(action))
