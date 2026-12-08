"""Publish the reviewed Kestrel frame assets on the preceding ordinary Shipping client."""
import os
import shutil
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(lab/'Tools/UI298'),str(lab/'Tools/RockStation613'),str(lab/'Tools')]
import release
from candidate_review import game,observe_stop_request
from Workflow import acceptance, plan
from Workflow.builds import digest, load, write
from Workflow.shared_markdown import insert_before

header='--header' in sys.argv
version=731 if header else 730
previous=730 if header else 729
study='ServiceHeader731' if header else 'K01Frames730'
out=lab/'Automation/Evidence'/study
normal=out/'normal'
prior=out.parent/('K01Frames730' if header else 'RobotDispatch729')/'normal'
service=out.parent/'ServiceEntryE2'
program=lab/'Builds'/f'Wayfarer-Playable-{version}'/'Windows'
host=lab/'Automation/Work'/(study+'Host')
entries=load(out/'bundle/files.json')
old=load(prior/'static.json')
assets=plan.HEADER_731 if header else plan.FRAMES_730
before={
    'batch_005_part_01067':'5f192280ef3a5e4f3d6b9943bb604dc5878bd33dd890b2211d4db1c286145aba',
    'batch_011_part_02333':'1c70b0c12de048c4ebeef8762ef37a5e34d8f674a22e00d2863ad75a59118989',
    'batch_005_part_01041':'794c9766f631ec8b7ba632d8f2c7aedeed577acf67fc9bab0b0b3686ba1010af',
    'batch_005_part_01117':'705e344db2dbe9ecbc058a70595de290a3d089726924f448cab5607a8069553d'}
if header:
    before={Path(n).stem:plan.FRAMES_730[n] for n in assets}

def stage():
    native=load(out/'reopen.json')
    assert native==load(out/'import.json') and old['version']==previous
    if header:
        assert native['mesh']=='/Game/Wayfarer/Meshes/batch_005_part_01067' and native['simpleCollisions']==0
        assert native['slots']==load(service/'reopen.json')['slots']
        assert all(digest(host/n)==sha for n,sha in assets.items())
        assert digest(out/'bundle/files.json')==plan.HEADER_BUNDLE_731
    else:
        assert load(service/'reopen.json')==load(service/'import.json')
        assert digest(out/'bundle/files.json')=='c9c181c31bf76d457dd14327d031235fdb31dc6e8bc3b96d13288544b5de3f5a'
    members=[line.rsplit('"',2)[1].split('HostProject/',1)[1] for line in (out/'bundle/io.txt').read_text('utf-8-sig').splitlines()]
    assert {Path(n).with_suffix('.uasset').as_posix() for n in members}==assets.keys()
    normal.mkdir(exist_ok=True)
    files={n:(Path(old['root'])/n,sha) for n,sha in old['hashes'].items()}
    guide='开始游玩.txt'
    data=files[guide][0].read_bytes()
    prior_mark=f'MAIN{previous}'.encode()
    assert data.count(prior_mark)==1
    guide_data=data.replace(prior_mark,f'MAIN{version}'.encode())
    if (normal/guide).exists():
        assert (normal/guide).read_bytes()==guide_data
    else:
        (normal/guide).write_bytes(guide_data)
    files[guide]=(normal/guide,digest(normal/guide))
    files.update({'WayfarerCandidate/Content/Paks/'+n:(out/'bundle'/n,sha) for n,sha in entries.items()})
    for n,(src,sha) in files.items():
        target=program/n
        if not target.exists():
            target.parent.mkdir(exist_ok=True,parents=True)
            os.link(src,target)
        assert digest(target)==sha,n
    assert {p.relative_to(program).as_posix() for p in program.rglob('*') if p.is_file()}==files.keys()
    write(normal/'static.json',dict(old,version=version,root=str(program),launcher=str(program/'逐光.exe'),
          exe=str(program/game.exe),hashes={n:s for n,(_,s) in files.items()}))

def photograph():
    seed=out.parent/'Circuit16/normal/shipping/720/crew-seed.json'
    for height in (720,1080):
        dest=normal/'shipping'/str(height)
        if not (dest/'captures.json').exists():
            game.capture('Distribution725',base_version=version,base_content_only=True,folder=dest,
                         height=height,seed=seed,fixed_step=True)
        phase=load(dest/'phase-110.json')
        safety=load(dest/'client-safety.json')
        captures=load(dest/'captures.json')
        assert not captures['testOnly'] and captures['clientSha256']==old['hashes'][game.exe.as_posix()]
        assert phase['actualPackagedClient'] and phase['passed'] and phase['presentationMetrics']['normalEntry']
        assert not any(phase[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
        assert safety['exitCode']==safety['endpoints']==safety['windows']==0
        write(normal/f'client{height}.json',dict(passed=True,normalEntry=True,sha256=captures['clientSha256'],
              pid=None,personalSaveAccessed=False,osInput=False,nativeWindows=0,resolution=[height*16//9,height],
              output=str(dest),report=str(dest/'phase-110.json')))

def install():
    shots=out/'normal'
    normal=out/'normal-r1' if header else shots
    if header:
        # Keep the first, incomplete capture list frozen. The corrected
        # receipt includes both images already emitted at each resolution.
        normal.mkdir(exist_ok=True)
        for name in ('static.json','client720.json','client1080.json'):
            if not (normal/name).exists():
                shutil.copy2(shots/name,normal/name)
            assert digest(normal/name)==digest(shots/name)
    if not header:
        observed=load(out/'fitted/phase-110.json')
        assert observed['passed'] and observed['presentationMetrics']['fixedFrames730']
        assert load(out/'fitted/captures.json')['images'].keys()=={'cargo.png','cockpit.png','boarding.png'}
    assessment=load(out/'visual-decision.json')
    if header:
        assert {f'normal/shipping/{height}/aisle.png' for height in (720,1080)}<=assessment['reviewed'].keys()
        assert digest(out/'bundle/files.json')==plan.HEADER_BUNDLE_731
    assert assessment['approved'] and all(digest(out/name)==sha for name,sha in assessment['reviewed'].items())
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    desktop=load(prior.parent/'desktop-installation.json')
    assert all(digest(Path(k['path']))==k['sha256'] for k in desktop['links'])
    release.playable.idle()
    game.guard.idle(lab)
    for n,sha in assets.items():
        target=lab/n
        backup=out/'rollback-editor'/n
        src=host/n
        assert digest(src)==sha
        if not backup.exists():
            assert digest(target)==before[target.stem],n
            backup.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(target,backup)
        assert digest(backup)==before[target.stem] and digest(target) in (sha,before[target.stem])
    for n,sha in assets.items():
        target=lab/n
        if digest(target)!=sha:
            tmp=target.with_suffix(f'.stage{version}')
            shutil.copy2(host/n,tmp)
            assert digest(tmp)==sha
            os.replace(tmp,target)
    files=[lab/n for n in assets]+[Path(__file__),Path(plan.__file__),Path(acceptance.__file__),Path(release.playable.__file__)]
    if header:
        files.append(Path(game.__file__))
    scope=plan.create(files,task=f'MAIN{version}',publish=True,baseline_runtime=True,baseline=prior/'static.json',
        surfaces=2,scope_review='Service doorway fixed header. The ordinary stock camera sequence also emits the reverse-facing cabinet control view.' if header else 'Four fixed visual frame meshes. Both faces dimensioned at the individual apertures; R3 sill, moving leaves, ship collision, runtime and saves retain their original owners.')
    write(normal/'acceptance-plan.json',scope)
    rows=[]
    for h in (720,1080):
        dest=shots/'shipping'/str(h)
        for n,sha in load(dest/'captures.json')['images'].items():
            rows.append(dict(height=h,state=n[:-4],sha256=sha,path=str(dest/n),sourceReceipt=str(normal/f'client{h}.json')))
    write(normal/'capture-plan.json',[dict(height=r['height'],state=r['state']) for r in rows])
    lock=acceptance.freeze(normal,version)
    sha=desktop['executableSha256']
    write(normal/'plan.json',dict(version=version,testOnly=False,hostRestored=True,normalExecutableSHA=sha,acceptancePlanSHA256=lock['planSHA256']))
    write(normal/'visual-review.json',dict(passed=True,sha256=sha,images=rows,assessment=str(out/'visual-decision.json')))
    if header:
        reopen=load(out/'reopen.json')
        native_key='reopenedNoCollision'
        assert reopen==load(out/'import.json') and reopen['simpleCollisions']==0
        write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],reopenedNoCollision=True,
              observer=str(out/'reopen.json'),meshes=assets))
    else:
        native_key='fourVisibleNoCollision'
        write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],fourVisibleNoCollision=True,
              observer=str(out/'fitted/phase-110.json'),meshes=assets))
    write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],inspectedBundle=entries))
    checks={'workflow-tests':('workflow.json','passed'),'focused-native':('native.json',native_key),
            'normal-entry':('client720.json','normalEntry'),'affected-client-720':('client720.json','passed'),
            'affected-client-1080':('client1080.json','passed')}
    write(normal/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(normal/'visual-review.json'),checks={
        k:dict(receipt=str(normal/n),sha256=digest(normal/n),assertions=['/'+field]) for k,(n,field) in checks.items()}))
    if not (normal/'installed.json').exists():
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,prior/'installed.json'
        client.install(previous,version)
    record=load(normal/'installed.json')
    assert record['version']==version and record['installed'] and record['replaced']==4
    all_paks=dict(desktop['installedContainers'],**entries)
    assert all(digest(Path(record['target'])/'WayfarerCandidate/Content/Paks'/n)==h for n,h in all_paks.items())
    assert digest(Path(desktop['executable']))==sha and all(digest(Path(k['path']))==k['sha256'] for k in desktop['links'])
    write(out/'desktop-installation.json',dict(desktop,version=version,task=f'MAIN{version}',rollback=record['rollback'],
          installedContainers=all_paks,visualReview=str(normal/'visual-review.json')))
    title='## MAIN730 · 红隼四处固定舱门框 E2'
    block=title+'\n\n维修区样件经 720p 通道及门脚斜看通过。货舱通道、驾驶舱与登船气闸按各自固定框适配，两档正式候选已验。桌面沿用原程序与个人档入口，保留第三版门槛、活动门叶与 MAIN729 回退。实拍与回执见 Automation/Evidence/K01Frames730。'
    anchor='## MAIN729 · 机器人首次派工优化 42'
    if header:
        anchor=title
        title='## MAIN731 · 红隼维修区门楣收平'
        block=title+'\n\n只更新维修区固定门框上沿，两档普通客户端原通道机位复核后更新桌面。原程序、存档入口与 MAIN730 回退均已保留；原图与安装回执见 Automation/Evidence/ServiceHeader731。'
    for doc in [lab/'Docs/ArtRequests.md',lab.parent/'Starship-Interior/docs/并行开发.md']:
        insert_before(doc,anchor,block,identity=title)
    print('Installed MAIN'+str(version),flush=True)

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='stage':
        stage()
        photograph()
    elif sys.argv[1]=='install':
        install()
    elif sys.argv[1]=='stage-only':
        stage()
    elif sys.argv[1]=='photograph':
        photograph()
    else:
        raise ValueError('Expected stage, stage-only, photograph, or install')
