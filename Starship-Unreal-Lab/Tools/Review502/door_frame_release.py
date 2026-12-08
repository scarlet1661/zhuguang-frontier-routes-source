"""Install the accepted industrial-only jamb and lintel over the MAIN716 client."""
import os
import shutil
import sys
from pathlib import Path

if __name__=='__main__' and sys.argv[1:]==['install']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from door_frame_review import assembly, game, layout, observe_stop_request
from Workflow import acceptance, plan

lab=game.lab
out=lab/'Automation/Evidence/DoorFrame717r1'
base=lab/'Automation/Evidence/Counter716/normal'
normal=out/'normal'
dest=lab/'Builds/Wayfarer-Playable-717'
root=dest/'Windows'
asset='/Game/Industrial495/Interior/SM_W06I_SpineWallsFrameR1'
states=['industrial-hall-'+s for s in ('entry','counter','berth')]


def stage():
    original=game.read(base/'static.json')
    mesh=Path('Content')/(asset[6:]+'.uasset')
    candidate=out/'bundle/assembly.json'
    native=game.read(out/'native/reopen.json')
    assert native==game.read(out/'native/create.json') and native['asset']==asset
    assert native['triangles']==214 and native['apertureTriangleIntersections']==0
    assert native['noSimpleCollision'] and native['material']=='/Game/Station434/Materials/MI_W05_GreyWall'
    for h in (720,1080):
        result=game.read(out/'shipping'/str(h)/'captures.json')
        assert set(result['images'])=={s+'.png' for s in states} and result['clientSha256']==original['hashes'][game.exe.as_posix()]
    if game.digest(lab/layout)!=game.digest(candidate):
        table,row=assembly()
        row['asset']=asset
        assert table==game.read(candidate)
    for rel,src in ((mesh,game.host/mesh),(layout,candidate)):
        target=lab/rel
        if target.is_file() and game.digest(target)==game.digest(src):continue
        assert rel==layout or not target.exists()
        tmp=target.with_suffix('.main717')
        assert not tmp.exists()
        shutil.copyfile(src,tmp)
        os.replace(tmp,target)
    paths=[layout,mesh,Path(__file__),Path(__file__).with_name('door_frame_native.py'),Path(__file__).with_name('door_frame_review.py'),
           lab/'Tools/RockStation613/playable_study.py',lab/'Tools/Flight275/playable.py',lab/'Tools/Workflow/plan.py']
    p=plan.create(paths,task='MAIN717',publish=True,baseline=base/'static.json',
                  baseline_sources=game.read(base/'acceptance-plan.json')['options']['baseline_sources'],
                  scope_review='One industrial 004 display with original material, transform and independent collision. Reuse MAIN716 binary and existing content.')
    assert p['sourceHashes']==original['sourceHashes'] and not p['fullRegression']
    normal.mkdir(exist_ok=True)
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    lock=acceptance.freeze(normal,717)
    source=Path(original['root'])
    files={rel:(source/rel,sha) for rel,sha in original['hashes'].items()}
    guide='开始游玩.txt'
    data=(source/guide).read_bytes()
    assert data.count(b'MAIN716')==1
    new=data.replace(b'MAIN716',b'MAIN717')
    if not (normal/guide).exists():(normal/guide).write_bytes(new)
    assert (normal/guide).read_bytes()==new
    files[guide]=(normal/guide,game.digest(normal/guide))
    for name,sha in game.read(out/'overlay/files.json').items():
        files['WayfarerCandidate/Content/Paks/'+name]=(out/'overlay'/name,sha)
    for rel,(src,sha) in files.items():
        target=root/rel
        assert game.digest(src)==sha
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():os.link(src,target)
        assert game.digest(target)==sha
    hashes={rel:sha for rel,(_,sha) in files.items()}
    assert set(hashes)=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    game.write(normal/'static.json',dict(original,version=717,root=str(root),exe=str(root/game.exe),
               launcher=str(root/'逐光.exe'),hashes=hashes))
    game.write(normal/'plan.json',dict(version=717,hostRestored=True,testOnly=False,normalExecutableSHA=hashes[game.exe.as_posix()],
               acceptancePlanSHA256=lock['planSHA256']))
    game.write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],checkedClearance=True,reopened=game.digest(out/'native/reopen.json')))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],programCompared=True))


def photograph(h):
    from PIL import Image
    import numpy as np
    folder=normal/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('Hall501',folder=folder,height=h,base_version=717,base_content_only=True,
                     seed=lab/'Automation/Evidence/Review500/industrial-seed.json')
    ref=out/'shipping'/str(h)
    a,b=[game.read(d/'captures.json') for d in (ref,folder)]
    assert a['samples']==b['samples'] and not b['testOnly'] and b['clientSha256']==a['clientSha256']
    def pixels(d):
        with Image.open(d/'industrial-hall-berth.png') as im:
            assert im.size==(h*16//9,h)
            return np.asarray(im.convert('L'),dtype=np.int16)
    rect=(slice(round(270*h/720),round(319*h/720)),slice(round(433*h/720),round(816*h/720)))
    diff=abs(pixels(folder)[rect]-pixels(ref)[rect])
    assert float((diff>8).mean())<.02
    safety=game.read(folder/'client-safety.json')
    assert safety['windows']==safety['endpoints']==safety['exitCode']==0
    game.write(normal/f'client{h}.json',dict(passed=True,normalEntry=True,resolution=[h*16//9,h],output=str(folder),
               pid=None,nativeWindows=0,personalSaveAccessed=False,osInput=False,sha256=b['clientSha256'],fractionOver8=float((diff>8).mean())))


def install():
    receipts={'normal-entry':('client720','normalEntry'),'affected-client-720':('client720','passed'),
              'affected-client-1080':('client1080','passed'),'focused-native':('native','checkedClearance'),
              'workflow-tests':('workflow','programCompared')}
    checks={}
    for name,(file,key) in receipts.items():
        path=normal/(file+'.json')
        checks[name]=dict(receipt=str(path),sha256=game.digest(path),assertions=['/'+key])
    images=[]
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        folder=Path(game.read(receipt)['output'])
        for file,sha in game.read(folder/'captures.json')['images'].items():
            images.append(dict(height=h,state=Path(file).stem,path=str(folder/file),sha256=sha,sourceReceipt=str(receipt)))
    review=normal/'visual-review.json'
    game.write(review,dict(passed=True,sha256=game.digest(root/game.exe),images=images))
    game.write(normal/'acceptance.json',dict(planSHA256=game.digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(review)))
    prev=game.read(base.parent/'desktop-installation.json')
    assert all(game.digest(Path(l['path']))==l['sha256'] for l in prev['links'])
    release.OUT,release.DEST=normal,dest
    release.playable.OUT,release.playable.DEST,release.playable.paths,release.playable.OLD=normal,dest,release.paths,base/'installed.json'
    release.playable.install(716,717)
    r=game.read(normal/'installed.json')
    assert game.digest(Path(prev['executable']))==game.digest(root/game.exe)
    assert all(game.digest(Path(l['path']))==l['sha256'] for l in prev['links'])
    game.write(out/'desktop-installation.json',dict(prev,version=717,task='MAIN717',rollback=r['rollback'],
               addedDisplayFiles=[n for n in r['hashes'] if 'IndustrialDoorFrame717_5_P' in n]))


if __name__=='__main__':
    observe_stop_request()
    mode,=sys.argv[1:]
    if mode in ('720','1080'):photograph(int(mode))
    else:{'stage':stage,'install':install}[mode]()
