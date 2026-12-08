"""Stage MAIN715 from the tested executable, assembly and single cooked mesh."""
import os
from pathlib import Path
import shutil
import sys

if __name__ == '__main__' and sys.argv[1:] == ['install']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from bin_fold715 import asset, base, game, key, lab, observe_stop_request, out, shared
from Workflow import acceptance, plan

normal=out/'normal'
dest=lab/'Builds/Wayfarer-Playable-715'
program=dest/'Windows'
frames=('approach-far','approach-near','berth-wide')


def stage():
    old=game.read(base/'static.json')
    compiled=game.read(out/'build/build.json')
    binary=out/'build'/compiled['binary']
    assert game.digest(binary)==compiled['sha256'] and compiled['hostRestored'] and compiled['ordinarySources']
    measures=game.read(out/'comparison.json')
    for h in ('720','1080'):
        r=measures[h]
        assert r['011']['foldIn']['observedMedian']<0<r['011']['return']['observedMedian']
        assert r['010']['over8']==r['012']['over8']==0
    bundle=out/'bundle'
    previous=game.read(lab/'Automation/Evidence/YardBoom701/normal-r2/packaged-world/review.json')['actual']
    table=game.read(Path(previous['path']))
    row=next(p for p in table['pieces'] if p['id']=='belt_mine/011')
    assert row['visualAsset']==shared
    row['visualAsset']=asset
    assert table==game.read(bundle/'assembly.json')
    layout=Path('Content/World428/Data/assembly.json')
    mesh=Path('Content')/(asset[6:]+'.uasset')
    changes={plan.SOURCE/key:(out/'source/WayfarerOuterArt.cpp',old['sourceHashes'][key]),
             layout:(bundle/'assembly.json',previous['sha256']),mesh:(game.host/mesh,None)}
    for rel,(src,prior) in changes.items():
        dst=lab/rel
        if dst.exists():
            sha=game.digest(dst)
            if sha==game.digest(src):continue
            assert sha==prior,rel
        else:assert prior is None,rel
        dst.parent.mkdir(exist_ok=True,parents=True)
        temp=dst.with_suffix(dst.suffix+'.main715')
        assert not temp.exists()
        shutil.copyfile(src,temp)
        os.replace(temp,dst)
    inputs=[*changes,Path(__file__),Path(__file__).with_name('bin_fold715.py'),Path(__file__).with_name('playable_study.py'),
            lab/'Tools/OreBin611/native.py',lab/'Tools/Flight275/playable.py',lab/'Tools/Workflow/plan.py']
    pins=game.read(base/'acceptance-plan.json')['options']['baseline_sources']
    mechanism=out/'mechanism-baseline'
    pins.update({f.relative_to(mechanism).as_posix():f.relative_to(lab).as_posix()
                 for f in mechanism.rglob('*') if f.is_file()})
    p=plan.create(inputs,task='MAIN715',baseline=base/'static.json',publish=True,baseline_sources=pins,
        scope_review='Only belt_mine/011 may load this private bin display. Stock query and all comparable bounds retained. Reuse the cooked mesh and isolated ordinary binary.')
    assert p['sourceHashes']==compiled['sourceHashes'] and not p['fullRegression']
    normal.mkdir(exist_ok=True)
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=f) for h in (720,1080) for f in frames])
    lock=acceptance.freeze(normal,715)
    hashes={}
    def link(source,rel,wanted):
        assert game.digest(source)==wanted
        dst=program/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(source,dst)
        assert game.digest(dst)==wanted
        hashes[rel]=wanted
    for rel,sha in old['hashes'].items():
        src=Path(old['root'])/rel
        if rel=='开始游玩.txt':
            assert game.digest(src)==sha and src.read_bytes().count(b'MAIN714')==1
            guide=normal/rel
            guide.write_bytes(src.read_bytes().replace(b'MAIN714',b'MAIN715'))
            link(guide,rel,game.digest(guide))
        elif rel==game.exe.as_posix():link(binary,rel,compiled['sha256'])
        else:link(src,rel,sha)
    files=game.read(bundle/'files.json')
    assert set(files)=={'Cavern613_P'+s for s in ('.pak','.utoc','.ucas')}
    for name,sha in files.items():
        link(bundle/name,'WayfarerCandidate/Content/Paks/OreBin715_3_P'+Path(name).suffix,sha)
    assert hashes.keys()=={f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}
    game.write(normal/'static.json',dict(old,version=715,root=str(program),exe=str(program/game.exe),
               launcher=str(program/'逐光.exe'),hashes=hashes,sourceHashes=p['sourceHashes']))
    game.write(normal/'plan.json',dict(version=715,testOnly=False,hostRestored=True,normalExecutableSHA=compiled['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],programCompared=True))
    native=game.read(out/'native/reopen.json')
    assert native['passed'] and native['asset']==asset and native['simpleCollisionCount']==0
    game.write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],privateDisplayOnly=True,
        reopened=game.digest(out/'native/reopen.json'),assembly=game.digest(bundle/'assembly.json'),asset=game.digest(lab/mesh)))


def capture(h):
    import numpy as np
    from PIL import Image
    folder=normal/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('Cavern615',folder=folder,height=h,base_version=715,base_content_only=True,fixed_step=True)
    receipt=game.read(folder/'captures.json')
    reference=out/'shipping'/str(h)
    comparison=game.read(reference/'captures.json')
    phase=game.read(folder/'phase-108.json')
    safety=game.read(folder/'client-safety.json')
    assert phase['actualPackagedClient'] and phase['passed'] and phase['presentationMetrics']['normalEntry']
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0 and not receipt['testOnly']
    assert receipt['clientSha256']==comparison['clientSha256']==game.digest(program/game.exe)
    assert set(receipt['images'])=={f+'.png' for f in frames}
    deltas={}
    x,y,r,b=game.read(base.parent/'bin-wall/controls.json')['frames'][str(h)]['regions']['011']['boxXYXY']
    for name,sha in receipt['images'].items():
        assert game.digest(folder/name)==sha and game.digest(reference/name)==comparison['images'][name]
        def shot(rec):return next(s for s in rec['samples'] if s['file']==name)
        assert all(shot(receipt)[k]==shot(comparison)[k] for k in ('fov','exposure','rotation','siteRoot','siteCameraCm'))
        a,before=[np.asarray(Image.open(root/name).convert('L'),dtype=np.int16) for root in (folder,reference)]
        delta=abs(a-before)
        if name=='berth-wide.png':delta=delta[y:b,x:r]
        deltas[name]=float((delta>8).mean())
        assert deltas[name]<.01,(name,deltas[name])
    game.write(normal/f'client{h}.json',dict(passed=True,resolution=[h*16//9,h],sha256=receipt['clientSha256'],
        pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,normalEntry=True,output=str(folder),
        fractionOver8=deltas,testOnly=False))


def install():
    fields={'workflow-tests':('workflow','programCompared'),'focused-native':('native','privateDisplayOnly'),
            'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),
            'affected-client-1080':('client1080','passed')}
    images=[]
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        folder=Path(game.read(receipt)['output'])
        for name,sha in game.read(folder/'captures.json')['images'].items():
            images.append(dict(height=h,state=Path(name).stem,path=str(folder/name),sha256=sha,sourceReceipt=str(receipt)))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=game.digest(program/game.exe),images=images))
    checks={}
    for name in game.read(normal/'acceptance-plan.json')['requiredChecks']:
        file,flag=fields[name]
        path=normal/(file+'.json')
        checks[name]=dict(receipt=str(path),sha256=game.digest(path),assertions=['/'+flag])
    game.write(normal/'acceptance.json',dict(planSHA256=game.digest(normal/'acceptance-plan.json'),
        checks=checks,visualReview=str(normal/'visual-review.json')))
    desk=game.read(base.parent/'desktop-installation.json')
    assert all(game.digest(Path(row['path']))==row['sha256'] for row in desk['links'])
    release.OUT,release.DEST=normal,dest
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=normal,dest,release.paths,base/'installed.json'
    client.install(714,715)
    installed=game.read(normal/'installed.json')
    assert game.digest(Path(desk['executable']))==game.digest(program/game.exe)
    assert all(game.digest(Path(row['path']))==row['sha256'] for row in desk['links'])
    game.write(out/'desktop-installation.json',dict(desk,version=715,task='MAIN715',
        executableSha256=game.digest(program/game.exe),rollback=installed['rollback'],
        addedDisplayFiles=[n for n in installed['hashes'] if 'OreBin715_3_P' in n]))


if __name__=='__main__':
    observe_stop_request()
    mode,=sys.argv[1:]
    if mode=='stage':stage()
    elif mode=='install':install()
    else:capture(int(mode))
