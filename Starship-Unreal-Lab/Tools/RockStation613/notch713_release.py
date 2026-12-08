"""Publish the C00 notch as one paired display/query change on MAIN712."""
import os
from pathlib import Path
import sys

if __name__ == '__main__' and sys.argv[1] in ('compile','install'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan
from Workflow.resource_budget import reserve

lab=game.lab
evidence=lab/'Automation/Evidence'
previous=evidence/'BenchLight712/normal'
out=evidence/'Notch713'
normal=out/'normal'
trial=evidence/'Environment669/contact-fit'
dest=lab/'Builds/Wayfarer-Playable-713'
program=dest/'Windows'
layout=Path('Content/World428/Data/environment571.json')
meshes=[Path('Content/Inspection669/SM_W04_Mine_RockMain_C00Notch.uasset'),Path('Content/Inspection669Contact/SM_C00Notch_Query.uasset')]
keys=['WayfarerRuntime/Private/'+n for n in ('WayfarerBeltEnvironment.cpp','WayfarerPackageAudit.cpp','WayfarerC00Manual713Audit.inl')]
frames=('approach-far','approach-near','berth-wide')
compiled=out/'compiled'


def archived():
    old=game.read(previous/'static.json')['sourceHashes']
    sources=plan.source_hashes(lab)
    archive=evidence/'Berth711/bench-light/release-baseline'
    pinned={k:archive/k for k in old if old[k]!=sources[k] and k not in keys}
    assert all(game.digest(p)==old[k] for k,p in pinned.items())
    assert set(sources)-set(old)=={keys[-1]}
    return pinned


def compile_normal():
    from beacon_distance671 import build
    compiled.mkdir(parents=True,exist_ok=True)
    pinned=archived()
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),compiled/'authorization.json',0)
    with reserve('build'):
        build(compiled,712,isolated_sources=pinned)
    r=game.read(compiled/'build.json')
    want=dict(game.read(previous/'static.json')['sourceHashes'])
    want.update({k:game.digest(lab/plan.SOURCE/k) for k in keys})
    assert r['ordinarySources'] and r['hostRestored'] and r['sourceHashes']==want


def package():
    folder=out/'normal/patch'
    folder.mkdir(parents=True,exist_ok=True)
    name='C00Notch713_P'
    original=trial/'bundle'
    cooked=lab/'Automation/Work/C00ContactFitCook/Windows'
    mappings=(original/'pak.txt').read_text('utf8')
    assert len(mappings.splitlines())==6
    (folder/'io.txt').write_bytes((original/'io.txt').read_bytes())
    (folder/'pak.txt').write_text(mappings.rstrip()+'\n'+f'"{lab/layout}" "../../../WayfarerCandidate/{layout.as_posix()}"\n','utf8')
    cmds=folder/'commands.txt'
    cmds.write_text(f'-Output="{folder/(name+".utoc")}" -ContainerName={name} -ResponseFile="{folder/"io.txt"}"\n','utf8')
    opts=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    tool=str(game.engine/'UnrealPak.exe')
    meta=cooked/'HostProject/Metadata'
    with reserve('cook'):
        if not (folder/'pak-safety.json').exists():
            game.run_tool([tool,game.project,'-CreateGlobalContainer='+str(folder/'global.utoc'),'-CookedDirectory='+str(cooked),
                           '-Commands='+str(cmds),'-ScriptObjects='+str(meta/'scriptobjects.bin'),'-PackageStoreManifest='+str(meta/'packagestore.manifest'),*opts],game.host,'iostore',folder)
            game.run_tool([tool,str(folder/(name+'.pak')),'-Create='+str(folder/'pak.txt'),*opts],game.host,'pak',folder)
        assert all(game.read(folder/(op+'-safety.json'))['exitCode']==0 for op in ('pak','iostore'))
        game.run_tool([tool,str(folder/(name+'.pak')),'-Extract',str(folder/'extracted'),'-Filter=*environment571.json',*opts],game.host,'extract-manifest',folder)
    table,=(folder/'extracted').rglob('environment571.json')
    assert game.digest(table)==game.digest(lab/layout)
    assert game.read(table)==game.read(trial.parent/'environment-candidate.json')
    return [folder/(name+ext) for ext in ('.pak','.ucas','.utoc')]


def stage():
    normal.mkdir(parents=True,exist_ok=True)
    prior=game.read(previous/'static.json')
    compilation=game.read(compiled/'build.json')
    reopened=game.read(trial/'reopen.json')
    assert reopened['sameTopology'] and reopened['queryFaces'] and not reopened['visualCollision']
    assert compilation['baseContent']==712 and compilation['ordinarySources'] and compilation['hostRestored']
    assert game.read(previous/'acceptance-verified.json')['passed']
    files=[*meshes,layout,*[plan.SOURCE/k for k in keys],Path(__file__),Path(__file__).with_name('playable_study.py'),
           lab/'Tools/Workflow/plan.py',lab/'Tools/Flight275/playable.py']
    p=plan.create(files,task='MAIN713',publish=True,baseline=previous/'static.json',
                  baseline_sources={k:f.relative_to(lab).as_posix() for k,f in archived().items()},
                  scope_review='C00-only paired rock display/query, with four isolated manual-flight cases in the normal binary.')
    assert p['sourceHashes']==compilation['sourceHashes'] and not p['fullRegression'],p['requiredChecks']
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=f) for h in (720,1080) for f in frames])
    lock=acceptance.freeze(normal,713)
    patches=package()
    hashes={}
    for rel,old in prior['hashes'].items():
        src=Path(prior['root'])/rel
        assert game.digest(src)==old
        dst=program/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        if rel=='开始游玩.txt':
            b=src.read_bytes()
            assert b.count(b'MAIN712')==1
            b=b.replace(b'MAIN712',b'MAIN713')
            if not dst.exists():dst.write_bytes(b)
            assert dst.read_bytes()==b
        else:
            if rel==game.exe.as_posix():
                src=compiled/compilation['binary']
                assert game.digest(src)==compilation['sha256']
            if not dst.exists():os.link(src,dst)
            assert game.digest(dst)==game.digest(src)
        hashes[rel]=game.digest(dst)
    for src in patches:
        dst=program/'WayfarerCandidate/Content/Paks'/src.name
        if not dst.exists():os.link(src,dst)
        assert game.digest(src)==game.digest(dst)
        hashes[dst.relative_to(program).as_posix()]=game.digest(dst)
    assert set(hashes)=={f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}
    game.write(normal/'static.json',dict(prior,version=713,root=str(program),exe=str(program/game.exe),launcher=str(program/'逐光.exe'),hashes=hashes,sourceHashes=p['sourceHashes']))
    game.write(normal/'plan.json',dict(version=713,testOnly=False,hostRestored=True,normalExecutableSHA=compilation['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],programCompared=True))
    game.write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],topologyVerified=True,reopenSHA=game.digest(trial/'reopen.json')))
    bad=next(r for r in game.read(trial.parent/'manual-clearance/review.json')['cookedSweep'] if r['id']=='throughSky')
    assert bad['firstHitIsC00'] and not clear_sky(bad['hit'],bad['travelM'])
    game.write(normal/'negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],oldCollisionRejected=True,oldTravelM=bad['travelM']))


def clear_sky(hit,travel):
    return not hit and travel>=1000


def receipt(folder):
    safety=game.read(folder/'client-safety.json')
    assert safety['windows']==safety['endpoints']==safety['exitCode']==0
    phase=game.read(folder/'phase-108.json')
    assert phase['passed'] and phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    assert phase['presentationMetrics']['normalEntry']
    return dict(passed=True,sha256=game.digest(program/game.exe),normalEntry=True,pid=None,
                output=str(folder),personalSaveAccessed=False,nativeWindows=0,osInput=False,testOnly=False)


def manual():
    folder=normal/'manual'
    if not (folder/'phase-108.json').exists():
        game.capture('C00Manual713',folder=folder,base_version=713,base_content_only=True)
    result=receipt(folder)
    m=game.read(folder/'phase-108.json')['presentationMetrics']
    cases={r['case']:r for r in m['cases']}
    assert set(cases)=={'throughSky','leftWall','rightWall','backWall'} and all(r['passed'] for r in cases.values())
    for key,field in [('query','asset'),('display','display')]:
        assert m[key].split('.')[0]==game.read(trial/'reopen.json')[field]
    for k,r in cases.items():
        if k=='throughSky':
            assert clear_sky(r['hitC00'],r['manualTravelM']) and not r['stopReason']
        else:
            assert r['hitC00'] and r['stopReason']=='collision_local' and r['finalSpeed']==0 and abs(r['predictedContactM']-r['manualTravelM'])<2
    game.write(normal/'manual.json',dict(result,cases=m['cases'],handoff=True))


def capture(h):
    import numpy as np
    from PIL import Image
    folder=normal/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('Cavern615',folder=folder,height=h,base_version=713,base_content_only=True)
    result=receipt(folder)
    run=game.read(folder/'captures.json')
    assert not run['testOnly'] and run['clientSha256']==result['sha256']
    assert set(run['images'])=={f+'.png' for f in frames}
    old=previous/'shipping'/str(h)
    isolated=trial.parent/'terminal/shipping'/str(h)
    measures={}
    for s in run['samples']:
        name=s['file']
        ref=next(v for v in game.read(old/'captures.json')['samples'] if v['file']==name)
        assert all(ref[k]==s[k] for k in ('siteCameraCm','siteRoot','rotation','exposure','fov','phase'))
        assert game.digest(folder/name)==run['images'][name]
        a,b=[np.asarray(Image.open(d/name).convert('L'),dtype=np.int16) for d in (old,folder)]
        diff=float((np.abs(a-b)>8).mean())
        assert diff<.01,(name,diff)
        measures[name]=dict(fractionOver8=diff)
        if name=='approach-far.png':
            x,y,r,t=[round(v*h/720) for v in (399,33,442,67)]
            aa,bb=a[y:t,x:r],b[y:t,x:r]
            sample=next(v for v in game.read(isolated/'phase-108.json')['presentationMetrics']['samples'] if v['file']==name)
            assert all(s[k]==sample[k] for k in ('siteCameraCm','siteRoot','rotation','exposure','fov'))
            assert game.digest(isolated/name)==game.read(isolated/'originals.json')[name]
            cc=np.asarray(Image.open(isolated/name).convert('L'),dtype=np.int16)[y:t,x:r]
            dark=(aa>50)&(bb<20)
            approved=(aa>50)&(cc<20)
            count=int(dark.sum())
            overlap=float((dark&approved).sum()/max(1,(dark|approved).sum()))
            assert count>60*(h/720)**2 and overlap>.8,(count,overlap)
            measures[name].update(openSkyPixels=count,overlapWithApproved=overlap)
    game.write(normal/f'client{h}.json',dict(result,resolution=[h*16//9,h],compared=measures))


def install():
    p=game.read(normal/'acceptance-plan.json')
    images=[]
    for h in (720,1080):
        client=normal/f'client{h}.json'
        folder=Path(game.read(client)['output'])
        for name,sha in game.read(folder/'captures.json')['images'].items():
            images.append(dict(height=h,state=Path(name).stem,path=str(folder/name),sha256=sha,sourceReceipt=str(client)))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=game.digest(program/game.exe),images=images))
    fields={'workflow-tests':('workflow','programCompared'),'focused-native':('native','topologyVerified'),'audit-negative':('negative','oldCollisionRejected'),
            'flight-handoff':('manual','handoff'),'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed')}
    checks={}
    for key in p['requiredChecks']:
        name,flag=fields[key]
        file=normal/(name+'.json')
        checks[key]=dict(receipt=str(file),sha256=game.digest(file),assertions=['/'+flag])
    game.write(normal/'acceptance.json',dict(checks=checks,planSHA256=game.digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    desk=game.read(previous.parent/'desktop-installation.json')
    assert all(game.digest(Path(l['path']))==l['sha256'] for l in desk['links'])
    release.OUT,release.DEST=normal,dest
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=normal,dest,release.paths,previous/'installed.json'
    client.install(712,713)
    installed=game.read(normal/'installed.json')
    assert installed['installed'] and game.digest(Path(desk['executable']))==game.digest(program/game.exe)
    assert all(game.digest(Path(l['path']))==l['sha256'] for l in desk['links'])
    game.write(out/'desktop-installation.json',dict(desk,version=713,task='MAIN713',executableSha256=game.digest(program/game.exe),rollback=installed['rollback']))


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='compile':compile_normal()
    elif sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='manual':manual()
    elif sys.argv[1]=='install':install()
    else:capture(int(sys.argv[1]))
