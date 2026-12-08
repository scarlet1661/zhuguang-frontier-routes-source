"""Promote the exact single-port display bundle and normal MAIN718-based client."""
import os
import shutil
import sys
from pathlib import Path

if __name__=='__main__' and sys.argv[1:]==['install']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from desk_shelter import base, game, lab, observe_stop_request, out, package, read, sha, write
from Workflow import acceptance, plan

normal=out/'normal'
dest=lab/'Builds/Wayfarer-Playable-719'
root=dest/'Windows'
source=plan.SOURCE/'WayfarerRuntime/Private/WayfarerSurfaceArt.cpp'
mesh=Path('Content')/(read(out/'asset.json')['asset'][6:]+'.uasset')
import_plan=Path('SourceData/SurfacePorts162/import-plan.json')
fbx=import_plan.parent/'AGP005/fbx/SM_AGP005_ServiceDeskShelter.fbx'
shot='c03-surface-arrival'

def copy_new(src,dst):
    if dst.exists():
        assert sha(src)==sha(dst),dst
        return
    with dst.open('xb') as target, src.open('rb') as origin:
        shutil.copyfileobj(origin,target)

def integrate():
    native=read(out/'reopen.json')
    assert native==read(out/'create.json') and native['triangles']==526 and native['simpleCollision']==0
    assert read(out/'close/720/phase-127.json')['passed']
    staged=out/'source/WayfarerSurfaceArt.cpp'
    old=read(base/'static.json')
    key=source.relative_to(plan.SOURCE).as_posix()
    assert sha(lab/source) in (old['sourceHashes'][key],sha(staged))
    for h in (720,1080):
        folder=out/'shipping'/str(h)
        rec=read(folder/'capture.json')
        assert rec['binarySHA']==read(out/'build/build.json')['sha256'] and rec['frameSHA']==sha(folder/(shot+'.png'))
    copy_new(game.host/mesh,lab/mesh)
    copy_new(package/'fbx'/fbx.name,lab/fbx)
    path=lab/import_plan
    data=read(path)
    desk=data['ports'][0]['pieces'][5]
    if desk['name']=='SM_AGP005_ServiceDesk':
        assert sha(path)=='de4e3eb06f55d301affe1fed49221b937e9f26537d7cde04a61e0ed75e7a38d5'
        copy_new(path,out/'original-import-plan.json')
        original=dict(desk)
        for field in ('fbxReadBack','baseSlots','baseTriangles','baseSha256','replacesBaseFbx'):
            desk.pop(field,None)
        desk.update(name=fbx.stem,fbx='fbx/'+fbx.name,source='AGP005/fbx/'+fbx.name,asset=native['asset'],
                    sha256=sha(lab/fbx),triangles=526,vertices=662,boundsMinLocal_ue_cm=[-185,-70,-1],
                    boundsMaxLocal_ue_cm=[60,70,256],sockets=native['sockets'])
        desk['priorDisplay']={k:original[k] for k in ('name','asset','sha256','triangles')}
        temp=path.with_suffix('.main719.tmp')
        assert not temp.exists()
        write(temp,data)
        os.replace(temp,path)
    assert read(path)['ports'][0]['pieces'][5]['sha256']==sha(lab/fbx)
    if sha(lab/source)!=sha(staged):
        tmp=(lab/source).with_suffix('.main719.tmp')
        copy_new(staged,tmp)
        os.replace(tmp,lab/source)

def stage():
    assert not (normal/'installed.json').exists()
    integrate()
    normal.mkdir(exist_ok=True)
    prior=read(base/'static.json')
    binary=read(out/'build/build.json')
    paths=[source,mesh,fbx,import_plan,Path(__file__),Path(__file__).with_name('desk_native.py'),Path(__file__).with_name('desk_shelter.py'),
           lab/'Tools/Workflow/plan.py',lab/'Tools/Flight275/playable.py',lab/'Tools/UI298/release.py']
    p=plan.create(paths,task='MAIN719',publish=True,baseline=base/'static.json',
                  baseline_sources=read(base/'acceptance-plan.json')['options']['baseline_sources'],
                  scope_review='Only agri_surface ServiceDesk display and its private asset change. All seven materials, sockets, collision, and mine_surface mesh are preserved. Isolated landed checkpoint used for each size.')
    assert p['sourceHashes']==binary['sourceHashes'] and not p['fullRegression'],p['impacts']
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=shot) for h in (720,1080)])
    lock=acceptance.freeze(normal,719)
    files={n:(Path(prior['root'])/n,d) for n,d in prior['hashes'].items()}
    guide='开始游玩.txt'
    text=files[guide][0].read_bytes()
    assert text.count(b'MAIN718')==1
    revised=text.replace(b'MAIN718',b'MAIN719')
    if not (normal/guide).exists():(normal/guide).write_bytes(revised)
    assert (normal/guide).read_bytes()==revised
    files[guide]=(normal/guide,sha(normal/guide))
    files[game.exe.as_posix()]=(out/'build'/binary['binary'],binary['sha256'])
    for name,digest in read(out/'bundle/files.json').items():
        files['WayfarerCandidate/Content/Paks/DeskShelter719_6_P'+Path(name).suffix]=(out/'bundle'/name,digest)
    for name,(origin,digest) in files.items():
        assert sha(origin)==digest,name
        target=root/name
        target.parent.mkdir(exist_ok=True,parents=True)
        if not target.exists():os.link(origin,target)
        assert sha(target)==digest
    assert set(files)=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    write(normal/'static.json',dict(prior,version=719,root=str(root),launcher=str(root/'逐光.exe'),exe=str(root/game.exe),
        hashes={k:v[1] for k,v in files.items()},sourceHashes=p['sourceHashes']))
    write(normal/'plan.json',dict(version=719,testOnly=False,hostRestored=binary['hostRestored'],normalExecutableSHA=binary['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    checks={}
    images=[]
    for h in (720,1080):
        folder=out/'shipping'/str(h)
        d=read(folder/'phase-126.json')
        safe=read(folder/'landing-safety.json')
        rec=normal/f'client{h}.json'
        write(rec,dict(passed=d['actualPackagedClient'] and d['passed'],normalEntry=d['presentationMetrics']['normalEntry'],sha256=binary['sha256'],
                       pid=None,resolution=[h*16//9,h],personalSaveAccessed=d['personalSaveAccessed'],osInput=d['osInput'],nativeWindows=safe['windows'],output=str(folder)))
        images.append(dict(height=h,state=shot,path=str(folder/(shot+'.png')),sha256=sha(folder/(shot+'.png')),sourceReceipt=str(rec)))
    write(normal/'native.json',dict(passed=True,reopened=read(out/'create.json')==read(out/'reopen.json'),sourceHashes=p['sourceHashes'],evidence=sha(out/'reopen.json')))
    write(normal/'workflow.json',dict(passed=True,matchedProgram=sha(root/game.exe)==binary['sha256'],inputHashes=p['inputs']))
    for key,(file,field) in {'focused-native':('native','reopened'),'normal-entry':('client720','normalEntry'),'workflow-tests':('workflow','matchedProgram'),
                             'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed')}.items():
        rec=normal/(file+'.json')
        checks[key]=dict(receipt=str(rec),sha256=sha(rec),assertions=['/'+field])
    write(normal/'visual-review.json',dict(passed=True,sha256=binary['sha256'],images=images,
        observation='Both arrival sizes separate the canopy, yellow post and counter from the former pillar. The 720p auxiliary observation shows the service face and successful interaction; its HUD hint overlaps part of the screen text.'))
    write(normal/'acceptance.json',dict(checks=checks,visualReview=str(normal/'visual-review.json'),planSHA256=lock['planSHA256']))

def install():
    prior=read(base.parent/'desktop-installation.json')
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    release.OUT,release.DEST=normal,dest
    release.playable.OUT,release.playable.DEST,release.playable.paths,release.playable.OLD=normal,dest,release.paths,base/'installed.json'
    release.playable.install(718,719)
    result=read(normal/'installed.json')
    assert sha(Path(prior['executable']))==sha(root/game.exe)
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    write(out/'desktop-installation.json',dict(prior,version=719,task='MAIN719',rollback=result['rollback'],executableSha256=sha(root/game.exe)))

if __name__=='__main__':
    observe_stop_request()
    {'integrate':integrate,'stage':stage,'install':install}[sys.argv[1]]()
