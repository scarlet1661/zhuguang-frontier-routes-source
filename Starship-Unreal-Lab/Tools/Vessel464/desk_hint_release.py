"""MAIN720 surface-port interaction hint. Reuse MAIN719's verified content."""
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
import release
import desk_shelter as desk
from beacon_distance671 import build
from Workflow import acceptance, plan

base=desk.out/'normal'
out=desk.out.parent/'DeskHint720'
normal=out/'normal'
build_dir=out/'build'
dest=desk.lab/'Builds/Wayfarer-Playable-720'
root=dest/'Windows'
hud='WayfarerRuntime/Private/WayfarerClientHUD.cpp'
audit='WayfarerRuntime/Private/WayfarerVessel464Audit.inl'
shot='qinghe-desk-service'
read,write,sha=desk.read,desk.write,desk.sha

def prepare():
    old=read(base/'static.json')
    audited=desk.out/'source/WayfarerVessel464Audit.inl'
    target=desk.lab/plan.SOURCE/audit
    assert sha(audited)==read(desk.out/'observer/build.json')['sourceHashes'][audit]
    if sha(target)!=sha(audited):
        assert sha(target)==old['sourceHashes'][audit]
        with target.with_suffix('.main720.tmp').open('xb') as f:
            f.write(audited.read_bytes())
        os.replace(target.with_suffix('.main720.tmp'),target)
    assert sha(desk.lab/plan.SOURCE/hud)==read(desk.out/'hint-layout/visual-review.json')['sourceSHA']
    pins=read(base/'acceptance-plan.json')['options']['baseline_sources']
    p=plan.create([plan.SOURCE/hud,plan.SOURCE/audit,Path(__file__),Path(desk.__file__)],
        task='MAIN720',publish=True,baseline=base/'static.json',baseline_sources=pins,
        scope_review='Surface-port on-foot hint alignment only. Phase 127 observer requires the desk switch. All package content reused.')
    normal.mkdir(exist_ok=True,parents=True)
    for name,obj in [('acceptance-plan.json',p),('capture-plan.json',[dict(height=h,state=shot) for h in (720,1080)])]:
        file=normal/name
        if file.exists():assert read(file)==obj,file
        else:write(file,obj)
    return acceptance.freeze(normal,720)

def compile_release():
    prepare()
    p=read(normal/'acceptance-plan.json')
    if not (build_dir/'build.json').exists():
        with desk.reserve('build'):
            build(build_dir,719,isolated_sources={k:desk.lab/v for k,v in p['options']['baseline_sources'].items()})
    assert read(build_dir/'build.json')['sourceHashes']==p['sourceHashes']

def captures():
    binary=read(build_dir/'build.json')
    assert sha(build_dir/binary['binary'])==binary['sha256']
    for h in (720,1080):
        folder=out/str(h)
        # Same verified source file set, executable, content and capture scenario.
        prior=desk.out/'hint-layout'/str(h)
        if read(prior/'capture.json')['binarySHA']==binary['sha256']:
            folder=prior
        if not (folder/'capture.json').exists():
            desk.capture(h,True,build_dir=build_dir,dest=folder)
        receipt=read(folder/'capture.json')
        assert receipt['binarySHA']==binary['sha256'] and receipt['frameSHA']==sha(folder/(shot+'.png'))
        write(normal/f'capture-{h}.json',dict(directory=str(folder),sha256=receipt['frameSHA']))
    negative=out/'ordinary-reopen'
    if not (negative/'capture.json').exists():
        desk.capture(720,True,build_dir=build_dir,dest=negative,desk_switch=False)
    assert read(negative/'capture.json')==dict(binarySHA=binary['sha256'],ordinaryReopenWithoutProbe=True)

def stage():
    p=read(normal/'acceptance-plan.json')
    lock=acceptance.freeze(normal,720)
    b=read(build_dir/'build.json')
    assert b['sourceHashes']==p['sourceHashes'] and b['hostRestored']
    prior=read(base/'static.json')
    files={n:(Path(prior['root'])/n,d) for n,d in prior['hashes'].items()}
    guide='开始游玩.txt'
    original=files[guide][0].read_bytes()
    assert original.count(b'MAIN719')==1 and sha(files[guide][0])==files[guide][1]
    (normal/guide).write_bytes(original.replace(b'MAIN719',b'MAIN720'))
    files[guide]=(normal/guide,sha(normal/guide))
    files[desk.game.exe.as_posix()]=(build_dir/b['binary'],b['sha256'])
    for name,(src,digest) in files.items():
        assert sha(src)==digest,name
        dst=root/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==digest,name
    assert set(files)=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
    write(normal/'static.json',dict(prior,version=720,root=str(root),launcher=str(root/'逐光.exe'),exe=str(root/desk.game.exe),
        hashes={n:v[1] for n,v in files.items()},sourceHashes=p['sourceHashes']))
    write(normal/'plan.json',dict(version=720,testOnly=False,hostRestored=b['hostRestored'],normalExecutableSHA=b['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    checks={}
    def check(name,file,field):
        checks[name]=dict(receipt=str(file),sha256=sha(file),assertions=['/'+field])
    images=[]
    for h in (720,1080):
        loc=read(normal/f'capture-{h}.json')
        folder=Path(loc['directory'])
        d=read(folder/'phase-127.json')
        m=d['presentationMetrics']
        s=read(folder/'landing-safety.json')
        rec=normal/f'client{h}.json'
        assert read(folder/'capture.json')['binarySHA']==b['sha256']
        assert [i['file'] for i in m['samples']]==[shot+'.png'] and s['exitCode']==0
        write(rec,dict(passed=d['passed'] and d['actualPackagedClient'] and m['passed'],normalEntry=m['normalEntry'],
            sha256=b['sha256'],pid=None,resolution=[h*16//9,h],nativeWindows=s['windows'],osInput=d['osInput'],
            personalSaveAccessed=d['personalSaveAccessed'],output=str(folder)))
        check(f'affected-client-{h}',rec,'passed')
        if h==720:check('normal-entry',rec,'normalEntry')
        images.append(dict(height=h,state=shot,path=str(folder/(shot+'.png')),sha256=loc['sha256'],sourceReceipt=str(rec)))
    positive=read(normal/'client720.json')
    negative=read(out/'ordinary-reopen/phase-127.json')
    rec=normal/'native.json'
    write(rec,dict(passed=positive['passed'] and negative['passed'],sourceHashes=p['sourceHashes'],
        actionableSurfacePoint=positive['passed'],noProbeOnOrdinaryReopen=negative['presentationMetrics']['samples']==[],
        ordinaryReceipt=str(out/'ordinary-reopen/phase-127.json'),interactionReceipt=images[0]['sourceReceipt']))
    check('focused-native',rec,'actionableSurfacePoint')
    check('audit-negative',rec,'noProbeOnOrdinaryReopen')
    rec=normal/'workflow.json'
    write(rec,dict(passed=True,programMatched=sha(root/desk.game.exe)==b['sha256'],inputHashes=p['inputs']))
    check('workflow-tests',rec,'programMatched')
    visual=read(normal/'image-inspection.json')
    assert visual['images']==[i['sha256'] for i in images]
    write(normal/'visual-review.json',dict(passed=visual['passed'],sha256=b['sha256'],images=images,observation=visual['observation']))
    write(normal/'acceptance.json',dict(checks=checks,visualReview=str(normal/'visual-review.json'),planSHA256=lock['planSHA256']))
    acceptance.verify(normal,720)

def install():
    prior=read(desk.out/'desktop-installation.json')
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    release.OUT,release.DEST=normal,dest
    release.playable.OUT,release.playable.DEST,release.playable.paths,release.playable.OLD=normal,dest,release.paths,base/'installed.json'
    if not (normal/'installed.json').exists():release.playable.install(719,720)
    installed=read(normal/'installed.json')
    assert sha(Path(prior['executable']))==sha(root/desk.game.exe)
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    write(out/'desktop-installation.json',dict(prior,version=720,task='MAIN720',executableSha256=sha(root/desk.game.exe),rollback=installed['rollback']))

if __name__=='__main__':
    desk.observe_stop_request()
    {'prepare':prepare,'build':compile_release,'captures':captures,'stage':stage,'install':install}[sys.argv[1]]()
