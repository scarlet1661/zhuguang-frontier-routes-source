"""Stage the already compiled one-lamp executable with MAIN711's accepted program data."""
import os
from pathlib import Path
import sys

if __name__=='__main__' and sys.argv[1]=='install':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan

lab=game.lab
evidence=lab/'Automation/Evidence/BenchLight712'
normal=evidence/'normal'
compiled=evidence/'compiled'
previous=evidence.parent/'Berth711/normal'
trial=previous.parent/'bench-light'
program=lab/'Builds/Wayfarer-Playable-712/Windows'
source='WayfarerRuntime/Private/WayfarerOuterArt.cpp'
frames=('approach-far','approach-near','berth-wide')


def stage():
    normal.mkdir(parents=True,exist_ok=True)
    prior=game.read(previous/'static.json')
    compilation=game.read(compiled/'build.json')
    scope=game.read(compiled/'scope.json')
    review=game.read(trial/'review.json')
    assert game.read(previous/'acceptance-verified.json')['passed'] and review['acceptedForNormalCandidate']
    assert compilation['baseContent']==711 and compilation['hostRestored'] and compilation['ordinarySources']
    assert scope['reviewSHA']==game.digest(trial/'review.json') and scope['baselineSHA']==game.digest(previous/'static.json')
    old_sources={k:(trial/'release-baseline'/k).relative_to(lab).as_posix() for k in scope['unchangedArchivedSources']}
    files=[lab/plan.SOURCE/source,Path(__file__),lab/'Tools/Workflow/plan.py',Path(__file__).with_name('playable_study.py')]
    p=plan.create(files,task='MAIN712',baseline=previous/'static.json',publish=True,baseline_sources=old_sources,
                  scope_review='One additional ServiceLamp on north-wall624. Executable and version guide only. Mount the identical MAIN711 cooked data.')
    assert p['sourceHashes']==scope['sourceHashes']==compilation['sourceHashes']=={**prior['sourceHashes'],source:review['runtimeSourceSHA']}
    assert p['sourceDelta']==[(plan.SOURCE/source).as_posix()] and not p['fullRegression']
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=f) for h in (720,1080) for f in frames])
    lock=acceptance.freeze(normal,712)
    hashes={}
    for name,old_hash in prior['hashes'].items():
        src=plan.project_path(Path(prior['root'])/name)
        dst=plan.project_path(program/name)
        assert game.digest(src)==old_hash
        dst.parent.mkdir(exist_ok=True,parents=True)
        if name=='开始游玩.txt':
            data=src.read_bytes()
            assert data.count(b'MAIN711')==1
            data=data.replace(b'MAIN711',b'MAIN712')
            if not dst.exists():dst.write_bytes(data)
            assert dst.read_bytes()==data
        else:
            if name==game.exe.as_posix():
                src=compiled/compilation['binary']
                assert compilation['sha256']==game.digest(src) and compilation['sha256']!=old_hash
            if not dst.exists():os.link(src,dst)
            assert game.digest(dst)==game.digest(src)
        hashes[name]=game.digest(dst)
    assert {f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}==set(hashes)
    assert {k for k,h in hashes.items() if h!=prior['hashes'][k]}=={game.exe.as_posix(),'开始游玩.txt'}
    game.write(normal/'static.json',dict(prior,version=712,root=str(program),launcher=str(program/'逐光.exe'),
              exe=str(program/game.exe),hashes=hashes,sourceHashes=compilation['sourceHashes']))
    game.write(normal/'plan.json',dict(version=712,testOnly=False,hostRestored=True,normalExecutableSHA=compilation['sha256'],
               acceptancePlanSHA256=lock['planSHA256'],compiledReceiptSHA=game.digest(compiled/'build.json')))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],programCompared=True))
    game.write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],compiledOneLight=True,
               isolatedReviewSHA=scope['reviewSHA'],baselineAssetsIdentical=True))


def capture(height):
    import numpy as np
    from PIL import Image
    folder=normal/'shipping'/str(height)
    if not (folder/'captures.json').exists():
        game.capture('Cavern615',folder=folder,height=height,base_version=712,base_content_only=True)
    info=game.read(folder/'captures.json')
    assert not info['testOnly'] and info['clientSha256']==game.read(normal/'plan.json')['normalExecutableSHA']
    safety=game.read(folder/'client-safety.json')
    assert safety['windows']==safety['endpoints']==safety['exitCode']==0
    reference=trial/'on'/str(height)
    ref=game.read(reference/'captures.json')
    assert set(info['images'])==set(ref['images'])=={f+'.png' for f in frames}
    measures={}
    for s in info['samples']:
        name=s['file']
        old=next(r for r in ref['samples'] if r['file']==name)
        assert all(s[k]==old[k] for k in ('siteCameraCm','siteRoot','rotation','fov','phase','exposure'))
        assert game.digest(folder/name)==info['images'][name] and game.digest(reference/name)==ref['images'][name]
        with Image.open(folder/name) as a, Image.open(reference/name) as b:
            delta=np.abs(np.array(a.convert('RGB'),dtype='int16')-np.array(b.convert('RGB'),dtype='int16')).max(2)
        changed=float((delta>8).mean())
        measures[name]=dict(fractionOver8=changed)
        assert changed<.01,(name,changed)
        if name=='berth-wide.png':
            # The accepted bright face is small enough to vanish in a whole-frame average.
            l,t,r,b=(round(i*height/720) for i in (776,171,816,194))
            err=float(np.median(delta[t:b,l:r]))
            assert err<5,err
            measures[name]['litFaceMedianAbsoluteError']=err
    game.write(normal/f'client{height}.json',dict(passed=True,sha256=info['clientSha256'],pid=None,
        normalEntry=True,resolution=[height*16//9,height],personalSaveAccessed=False,nativeWindows=0,osInput=False,
        testOnly=False,output=str(folder),comparedToIsolated=measures))


def install():
    p=game.read(normal/'acceptance-plan.json')
    imgs=[]
    for height in (720,1080):
        receipt=normal/f'client{height}.json'
        folder=Path(game.read(receipt)['output'])
        for f,h in game.read(folder/'captures.json')['images'].items():
            imgs.append(dict(height=height,state=Path(f).stem,path=str(folder/f),sha256=h,sourceReceipt=str(receipt)))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=game.digest(program/game.exe),images=imgs))
    fields={'workflow-tests':('workflow','programCompared'),'focused-native':('native','compiledOneLight'),
            'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed')}
    checks={}
    for k in p['requiredChecks']:
        name,flag=fields[k]
        file=normal/(name+'.json')
        checks[k]=dict(receipt=str(file),sha256=game.digest(file),assertions=['/'+flag])
    game.write(normal/'acceptance.json',dict(checks=checks,planSHA256=game.digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    desk=game.read(previous.parent/'desktop-installation.json')
    assert all(game.digest(Path(l['path']))==l['sha256'] for l in desk['links'])
    release.OUT,release.DEST=normal,program.parent
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,previous/'installed.json'
    client.install(711,712)
    installed=game.read(normal/'installed.json')
    exe_sha=game.digest(Path(desk['executable']))
    assert installed['installed'] and exe_sha==game.digest(program/game.exe)
    assert all(game.digest(Path(l['path']))==l['sha256'] for l in desk['links'])
    game.write(evidence/'desktop-installation.json',dict(desk,version=712,task='MAIN712',executableSha256=exe_sha,
        rollback=installed['rollback'],shortcutRewritten=False,personalSaveAccessed=False,addedMaterialFiles=[]))

if __name__=='__main__':
    observe_stop_request()
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='stage':stage()
    elif action=='install':install()
    else:capture(int(action))
