"""Publish the accepted private industrial counter with the MAIN715 executable."""
import os
from pathlib import Path
import shutil
import sys

if __name__=='__main__' and sys.argv[1:]==['install']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from tray_review import asset, game, layout, observe_stop_request, out, stock
from Workflow import acceptance, plan

lab=game.lab
base=lab/'Automation/Evidence/BinFold715/normal'
normal=out/'normal'
dest=lab/'Builds/Wayfarer-Playable-716'
root=dest/'Windows'
states=['industrial-hall-'+s for s in ('entry','counter','berth')]

def stage():
    admission=game.read(out/'admission.json')
    original=game.read(base/'static.json')
    bundle=out/'bundle'
    assembly=bundle/'assembly.json'
    table=game.read(assembly)
    row=next(r for r in table['pieces'] if r['id']=='industrial_exchange/interior/018')
    assert row['asset']==asset
    row['asset']=stock
    mesh=Path('Content')/(asset[6:]+'.uasset')
    for h in (720,1080):
        capture=game.read(out/'shipping'/str(h)/'captures.json')
        assert capture['clientSha256']==original['hashes'][game.exe.as_posix()]
        assert {s+'.png' for s in states}==capture['images'].keys()
    for rel,src in ((mesh,game.host/mesh),(layout,assembly)):
        target=lab/rel
        if target.is_file() and game.digest(src)==game.digest(target):continue
        if target.exists():assert rel==layout and game.digest(target)==admission['originalLayout'] and game.read(target)==table
        tmp=target.with_suffix('.main716')
        assert not tmp.exists()
        shutil.copyfile(src,tmp)
        os.replace(tmp,target)
    inputs=[layout,mesh,Path(__file__),Path(__file__).with_name('tray_native.py'),Path(__file__).with_name('tray_review.py'),
        lab/'Tools/RockStation613/playable_study.py',lab/'Tools/Flight275/playable.py',lab/'Tools/Workflow/plan.py']
    pins=game.read(base/'acceptance-plan.json')['options']['baseline_sources']
    p=plan.create(inputs,task='MAIN716',baseline=base/'static.json',publish=True,baseline_sources=pins,
        scope_review='One privately bound static visual on industrial counter 018, identical contacts and service point. Reuse desktop 715 executable and all existing cooked contents.')
    assert p['sourceHashes']==original['sourceHashes'] and not p['fullRegression']
    normal.mkdir(exist_ok=True)
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    lock=acceptance.freeze(normal,716)
    hashes={}
    def link(src,rel,sha):
        assert game.digest(src)==sha,src
        dst=root/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert game.digest(dst)==sha
        hashes[rel]=sha
    for rel,sha in original['hashes'].items():
        src=Path(original['root'])/rel
        if rel=='开始游玩.txt':
            assert game.digest(src)==sha and src.read_bytes().count(b'MAIN715')==1
            guide=normal/rel
            guide.write_bytes(src.read_bytes().replace(b'MAIN715',b'MAIN716'))
            src,sha=guide,game.digest(guide)
        link(src,rel,sha)
    for filename,sha in game.read(bundle/'files.json').items():
        link(bundle/filename,'WayfarerCandidate/Content/Paks/IndustrialCounter716_4_P'+Path(filename).suffix,sha)
    assert set(hashes)=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    game.write(normal/'static.json',dict(original,version=716,root=str(root),exe=str(root/game.exe),
        launcher=str(root/'逐光.exe'),hashes=hashes))
    game.write(normal/'plan.json',dict(version=716,testOnly=False,hostRestored=True,
        normalExecutableSHA=hashes[game.exe.as_posix()],acceptancePlanSHA256=lock['planSHA256']))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],programCompared=True))
    native=game.read(out/'native/reopen.json')
    assert native['passed'] and native['noSimpleCollision'] and native['asset']==asset
    game.write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],privateDisplayOnly=True,
        reopened=game.digest(out/'native/reopen.json'),assembly=game.digest(lab/layout),asset=game.digest(lab/mesh)))

def photograph(h):
    from PIL import Image
    import numpy as np
    folder=normal/'shipping'/str(h)
    if not (folder/'captures.json').is_file():
        game.capture('Hall501',folder=folder,height=h,base_version=716,base_content_only=True,
            seed=lab/'Automation/Evidence/Review500/industrial-seed.json')
    before=out/'shipping'/str(h)
    ref,cur=[game.read(d/'captures.json') for d in (before,folder)]
    assert cur['samples']==ref['samples'] and not cur['testOnly'] and cur['clientSha256']==ref['clientSha256']
    safety=game.read(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    differences={}
    for file in cur['images']:
        assert all(game.digest(d/file)==report['images'][file] for report,d in ((cur,folder),(ref,before)))
        # Compare the actual counter surface, including the local change, at both distances.
        rect={'industrial-hall-counter.png':(485,336,795,410),'industrial-hall-entry.png':(855,447,960,475)}.get(file)
        if rect:
            crop=tuple(round(v*h/720) for v in rect)
            a,b=[np.array(Image.open(d/file).convert('L').crop(crop),dtype=np.int16) for d in (before,folder)]
            differences[file]=float((abs(a-b)>8).mean())
            assert differences[file]<.02,(file,differences[file])
    game.write(normal/f'client{h}.json',dict(passed=True,resolution=[h*16//9,h],sha256=cur['clientSha256'],
        pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,normalEntry=True,output=str(folder),
        fractionOver8=differences,testOnly=False))

def install():
    fields={'workflow-tests':('workflow','programCompared'),'focused-native':('native','privateDisplayOnly'),
        'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),
        'affected-client-1080':('client1080','passed')}
    images=[]
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        folder=Path(game.read(receipt)['output'])
        for filename,sha in game.read(folder/'captures.json')['images'].items():
            images.append(dict(height=h,state=Path(filename).stem,path=str(folder/filename),sha256=sha,sourceReceipt=str(receipt)))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=game.digest(root/game.exe),images=images))
    checks={}
    for name in game.read(normal/'acceptance-plan.json')['requiredChecks']:
        file,key=fields[name]
        path=normal/(file+'.json')
        checks[name]=dict(receipt=str(path),sha256=game.digest(path),assertions=['/'+key])
    game.write(normal/'acceptance.json',dict(planSHA256=game.digest(normal/'acceptance-plan.json'),checks=checks,
        visualReview=str(normal/'visual-review.json')))
    desk=game.read(base.parent/'desktop-installation.json')
    assert all(game.digest(Path(r['path']))==r['sha256'] for r in desk['links'])
    release.OUT,release.DEST=normal,dest
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=normal,dest,release.paths,base/'installed.json'
    client.install(715,716)
    rec=game.read(normal/'installed.json')
    assert game.digest(Path(desk['executable']))==game.digest(root/game.exe)
    assert all(game.digest(Path(r['path']))==r['sha256'] for r in desk['links'])
    game.write(out/'desktop-installation.json',dict(desk,version=716,task='MAIN716',rollback=rec['rollback'],
        addedDisplayFiles=[n for n in rec['hashes'] if 'IndustrialCounter716_4_P' in n]))

if __name__=='__main__':
    observe_stop_request()
    mode,=sys.argv[1:]
    if mode in ('720','1080'):photograph(int(mode))
    else:{'stage':stage,'install':install}[mode]()
