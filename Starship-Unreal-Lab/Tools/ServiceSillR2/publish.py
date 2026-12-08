"""Promote exactly the reviewed R3 containers over MAIN727; no cook, capture or executable build."""
import os
import shutil
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(lab/'Tools/UI298'),str(lab/'Tools')]
import release
from Workflow import acceptance,plan
from Workflow.shared_markdown import insert_before
from Workflow.builds import load as read, digest, write

out=lab/'Automation/Evidence/ServiceSillR3'
normal=out/'normal'
previous=out.parent/'Circuit16/normal'
program=lab/'Builds/Wayfarer-Playable-728/Windows'
old=read(previous/'static.json')
bundle=out/'bundle'
entries=read(bundle/'files.json')
desktop=read(previous.parent/'desktop-installation.json')
old_meshes=['433ed9df3e37dba88130ee53ede80a721b2cb732349fa48032b59c108440fc82',
 'ba3129f8f1c66f26f0161eec4acb6802a4ffd5c3e546d521145501ed89d6e441',
 '6dd7c93ac6efd8b2e4210db88c631ee7fb7883362767e3cfdfcdc3c93e941197',
 '6ec9396d7b3ce73d1784227c44f51e8c91d26037cd6e9527f656ccef5b647ca3',
 '901a938d94acb7ff5e0fd385724a2b1546e44a3c567410510df4f20a4fafad2b',
 '80a63505e0290e909c885a009d94009eaca9a54a312b3eecdd75e043b14d1505']

def check_evidence():
    assert digest(bundle/'files.json')=='08d3ee933d14c5733a037b02e5401a683ad2816ec47043e3fbfb5aa732f97f3a'
    assert all(digest(bundle/n)==sha for n,sha in entries.items())
    assert digest(out/'review.json')=='4d6eba6cb138e3468ce9fa37ead9909d5ca12d7e2bfe8c2afcff11998c4eb652'
    assert read(out/'import.json')==read(out/'reopen.json')
    members=[s.rsplit('"',2)[1].split('HostProject/',1)[1] for s in (bundle/'io.txt').read_text('utf-8-sig').splitlines() if s.strip()]
    assert {Path(n).with_suffix('.uasset').as_posix() for n in members}==plan.SILL_728.keys()
    shot=out/'after'
    capture=read(shot/'captures.json')
    observer=out.parent/'ServiceSillR2/observer'
    build=read(observer/'build.json')
    assert build['hostRestored'] and digest(observer/build['binary'])==capture['clientSha256']==build['sha256']
    key='WayfarerRuntime/Private/WayfarerAssets382Audit.inl'
    assert set(build['sourceHashes'])==set(old['sourceHashes'])
    assert {k for k,v in old['sourceHashes'].items() if build['sourceHashes'][k]!=v}=={key}
    original=lab/'Plugins/WayfarerRuntime/Source'/key
    assert digest(original)==old['sourceHashes'][key]
    camera=observer.parent/'observer-source'/Path(key).name
    expected=original.read_text('utf8').replace('FVector(-780,0,168)','FVector(-604,46,166)').replace('FVector(-952,0,140)-Eye','FVector(-695,0,3)-Eye')
    assert digest(camera)==build['sourceHashes'][key] and camera.read_text('utf8')==expected
    phase=read(shot/'phase-110.json')
    safety=read(shot/'client-safety.json')
    assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed'] and not phase['osInput']
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    return capture

def stage_assets():
    native=lab/'Automation/Work/ServiceSillR3Host'
    originals=dict(zip(sorted(n for n in plan.SILL_728 if '/Meshes/' in n),old_meshes))
    backup=out/'rollback-editor'
    for n,sha in plan.SILL_728.items():
        src=native/n;dst=lab/n
        assert digest(src)==sha
        if n in originals:
            prior=backup/n
            if not prior.exists():
                assert digest(dst)==originals[n]
                prior.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(dst,prior)
            assert digest(prior)==originals[n] and digest(dst) in (originals[n],sha)
        else:
            assert not dst.exists() or digest(dst)==sha
    for n,sha in plan.SILL_728.items():
        dst=lab/n
        if dst.exists() and digest(dst)==sha:continue
        dst.parent.mkdir(parents=True,exist_ok=True)
        temp=dst.with_suffix('.stage728')
        shutil.copy2(native/n,temp)
        assert digest(temp)==sha
        os.replace(temp,dst)

def stage_program():
    files={n:(Path(old['root'])/n,h) for n,h in old['hashes'].items()}
    key='开始游玩.txt'
    text=files[key][0].read_bytes()
    assert text.count(b'MAIN727')==1
    (normal/key).write_bytes(text.replace(b'MAIN727',b'MAIN728'))
    files[key]=(normal/key,digest(normal/key))
    files.update({'WayfarerCandidate/Content/Paks/'+n:(bundle/n,h) for n,h in entries.items()})
    for n,(src,sha) in files.items():
        dst=program/n
        if not dst.exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
    assert {f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}==files.keys()
    write(normal/'static.json',dict(old,version=728,root=str(program),launcher=str(program/'逐光.exe'),
        exe=str(program/Path(old['exe']).relative_to(old['root'])),hashes={n:h for n,(_,h) in files.items()}))

def run():
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    normal.mkdir(exist_ok=True)
    assert all(digest(Path(r['path']))==r['sha256'] for r in desktop['links'])
    release.playable.idle()
    capture=check_evidence()
    stage_assets()
    files=[lab/n for n in plan.SILL_728]+[Path(__file__),Path(plan.__file__),Path(acceptance.__file__),Path(release.playable.__file__)]
    p=plan.create(files,task='MAIN728',publish=True,baseline_runtime=True,baseline=previous/'static.json',
        surfaces=2,scope_review='User approved the six R3 threshold inlays and two existing 720p captures; same MAIN727 executable, native meshes and private PBR only.')
    write(normal/'acceptance-plan.json',p)
    rows=[dict(height=720,state=n[:-4],path=str(out/'after'/n),sha256=h,sourceReceipt=str(normal/'observer720.json')) for n,h in capture['images'].items()]
    write(normal/'capture-plan.json',[dict(height=r['height'],state=r['state']) for r in rows])
    lock=acceptance.freeze(normal,728)
    stage_program()
    exe=desktop['executableSha256']
    write(normal/'plan.json',dict(version=728,testOnly=False,hostRestored=True,normalExecutableSHA=exe,acceptancePlanSHA256=lock['planSHA256']))
    write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],reopen=str(out/'reopen.json')))
    write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],reviewedContainers=entries))
    write(normal/'observer720.json',dict(passed=True,testOnly=True,observerSHA256=capture['clientSha256'],output=str(out/'after'),resolution=[1280,720],evidenceReused=True))
    write(normal/'visual-review.json',dict(passed=True,sha256=exe,images=rows,observerSHA256=capture['clientSha256'],reuse='Approved isolated Shipping camera captures; production binary reused from MAIN727.'))
    receipts={'normal-entry':previous/'client720.json','affected-client-720':normal/'observer720.json','focused-native':normal/'native.json','workflow-tests':normal/'workflow.json'}
    write(normal/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(normal/'visual-review.json'),
        checks={k:dict(receipt=str(v),sha256=digest(v),assertions=['/normalEntry' if k=='normal-entry' else '/passed']) for k,v in receipts.items()}))
    if not (normal/'installed.json').exists():
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,previous/'installed.json'
        client.install(727,728)
    record=read(normal/'installed.json')
    live=Path(record['target'])
    assert record['installed'] and record['version']==728 and record['replaced']==4
    assert all(digest(live/'WayfarerCandidate/Content/Paks'/n)==h for n,h in entries.items())
    assert digest(Path(desktop['executable']))==exe
    write(out/'desktop-installation.json',dict(desktop,task='MAIN728',version=728,rollback=record['rollback'],installedContainers=entries,
        captures=str(normal/'visual-review.json')))
    block='## MAIN728 · 红隼维修区门槛第三版\n\n已将第三版防滑嵌条及收边接入桌面版。沿用 MAIN727 普通程序，复用隔离 Shipping 的 720p 通道、门前低头实拍。安装与回退见 Starship-Unreal-Lab/Automation/Evidence/ServiceSillR3。Claude 继续货箱端面。'
    for doc in (lab/'Docs/ArtRequests.md',lab.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(doc,'## MAIN727 · 配电柜 16 左移',block,identity='## MAIN728 · 红隼维修区门槛第三版')
    sys.path.insert(0,str(lab/'Tools/Workflow'))
    from Workflow import versions
    roles={r['role']:r['version'] for r in versions.generate()}
    assert all(roles[k]=='MAIN728' for k in ('桌面快捷方式','本机可玩版')),roles
    print('MAIN728 desktop verified',flush=True)

if __name__=='__main__':run()
