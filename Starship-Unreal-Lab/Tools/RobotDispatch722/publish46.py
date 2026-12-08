"""Build dispatch 46 with the released MAIN752 assets and check its first dispatch once."""
import os
from pathlib import Path
import shutil
import sys

from dispatch import build, game, lab, observe_stop_request, release, reserve, seed, src
from Workflow import acceptance, plan
from Workflow.builds import digest, load, write

evidence = lab/'Automation/Evidence'
previous = evidence/'NoseCowl752/normal'
out = evidence/'RobotDispatch754'
normal = out/'normal'
compiled = out/'shipping-build'
program = lab/'Builds/Wayfarer-Playable-754/Windows'
exe = game.exe.as_posix()
guide = '开始游玩.txt'
review_path = evidence/'RobotGround46Review/review.json'


def stage():
    old = load(previous/'static.json')
    desktop = load(previous.parent/'desktop-installation.json')
    installed=load(previous/'installed.json')
    assert old['version']==installed['version']==752 and installed['installed'] and old['passed'] and not old['testOnly']
    assert installed['hashes']==old['hashes']
    assert digest(Path(desktop['executable']))==desktop['executableSha256']==old['hashes'][exe]
    assert all(digest(Path(link['path']))==link['sha256'] for link in desktop['links'])
    review = load(review_path)
    assert digest(previous/'static.json')==review['sourceManifest']['752']['sha256']
    originals = load(evidence/'InterfaceCopy747r2/normal/acceptance-plan.json')['options']['baseline_sources']
    pins = {k:v for k,v in originals.items() if digest(src/k)!=old['sourceHashes'][k]}
    normal.mkdir(parents=True, exist_ok=True)
    p = plan.create([src/n for n in plan.DISPATCH_754], task='MAIN754', publish=True,
                    baseline=previous/'static.json', baseline_sources=pins,
                    scope_review='Only the two reviewed robot-ground files. Reuse MAIN752 cooked assets and dispatch 46 performance evidence. One regular Shipping dispatch confirms physical attendance on the independent Haven save.')
    assert p['sourceHashes']==dict(old['sourceHashes'], **plan.DISPATCH_754)
    assert p['configHashes']==load(previous/'acceptance-plan.json')['configHashes']
    assert set(p['requiredChecks'])=={'focused-native','affected-client-720','normal-entry'}
    shots = [dict(height=720,state=name) for name in ('standby','at-console')]
    for name, value in [('acceptance-plan.json',p),('capture-plan.json',shots)]:
        target=normal/name
        if target.is_file():
            assert load(target)==value, name
        else:
            write(target,value)
    lock = acceptance.freeze(normal,754)
    if not (compiled/'build.json').is_file():
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'build-authorization.json',0)
        with reserve('build'):
            build(compiled,752,isolated_sources={k:lab/v for k,v in pins.items()})
    result=load(compiled/'build.json')
    binary=compiled/result['binary']
    assert result['ordinarySources'] and result['hostRestored'] and result['sourceHashes']==p['sourceHashes']
    assert digest(binary)==result['sha256'] and result['sha256'] not in {*review['observerBinarySHA256'].values(), old['hashes'][exe]}
    old_root=Path(old['root'])
    guide_bytes=(old_root/guide).read_bytes()
    assert guide_bytes.count(b'MAIN752')==1 and digest(old_root/guide)==old['hashes'][guide]
    (normal/guide).write_bytes(guide_bytes.replace(b'MAIN752', b'MAIN754'))
    hashes=dict(old['hashes'])
    hashes[exe]=result['sha256']
    hashes[guide]=digest(normal/guide)
    for name,h in hashes.items():
        source={exe:binary,guide:normal/guide}.get(name,old_root/name)
        target=program/name
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            if name in (exe,guide):
                shutil.copyfile(source,target)
            else:
                os.link(source,target)
        assert digest(target)==h,name
    assert {k for k in hashes if old['hashes'][k]!=hashes[k]}=={exe,guide}
    write(normal/'static.json',dict(old,version=754,root=str(program),exe=str(program/exe),
          launcher=str(program/'逐光.exe'),sourceHashes=p['sourceHashes'],hashes=hashes))
    write(normal/'plan.json',dict(version=754,testOnly=False,hostRestored=True,normalExecutableSHA=result['sha256'],
          acceptancePlanSHA256=lock['planSHA256'],compilerReceipt=str(compiled/'build.json'),baselineVersion=752))
    print('MAIN754 normal Shipping staged',result['sha256'],flush=True)


def capture():
    run=normal/'shipping/720'
    static=load(normal/'static.json')
    assert digest(seed)==load(review_path)['seedSHA256']
    assert digest(program/game.exe)==static['hashes'][exe]
    if not (run/'captures.json').exists():
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'capture-authorization.json',0)
        game.capture('RobotDispatch722',folder=run,height=720,seed=seed,base_version=754,base_content_only=True)
    raw=load(run/'phase-104.json')
    frame=raw['presentationMetrics']
    shots=load(run/'captures.json')
    safety=load(run/'client-safety.json')
    assert raw['passed'] and raw['actualPackagedClient'] and frame['normalEntry'] and frame['arrived']
    assert (frame['arrivalTicks'],frame['feet'])==(738,'X=-813.482 Y=141.669 Z=1.730'),frame
    assert frame['reason']=='worker reached engineering; awaiting authorization'
    assert [(s['file'],s['atStation']) for s in frame['samples']]==[('standby.png',False),('at-console.png',True)]
    assert shots['clientSha256']==static['hashes'][exe] and not shots['testOnly']
    assert digest(run/'crew-seed.json')==digest(seed)
    assert safety['windows']==safety['endpoints']==safety['exitCode']==0 and not raw['personalSaveAccessed'] and not raw['osInput']
    write(normal/'client720.json',dict(passed=True,sha256=shots['clientSha256'],pid=None,resolution=[1280,720],
          normalEntry=frame['normalEntry'],arrived=frame['arrived'],arrivalTicks=frame['arrivalTicks'],feet=frame['feet'],
          reason=frame['reason'],nativeWindows=safety['windows'],personalSaveAccessed=raw['personalSaveAccessed'],
          osInput=raw['osInput'],output=str(run),testOnly=False,seedSha256=digest(seed)))
    print('First dispatch reached engineering',frame['feet'],flush=True)


def install(judgement):
    if not judgement.strip():
        raise ValueError('Inspect the two Shipping captures before installing')
    static = load(normal/'static.json')
    baseline = load(previous/'static.json')
    plan_record=load(normal/'acceptance-plan.json')
    source_proof=load(out/'source-integration.json')
    prior_review=load(review_path)
    assert source_proof['patchSHA256']==prior_review['patchSHA256']
    for name,sha in plan.DISPATCH_754.items():
        historical=prior_review['historicalSourceComparison'][Path(name).name]
        assert historical['linesIdentical'] and historical['candidateSHA256']==static['sourceHashes'][name]==sha
    coverage=lab.parent/prior_review['case45']
    assert digest(coverage)==prior_review['historicalRegressionEvidence']['coverageCasesSHA256']
    assert all(r['arrivalTicks']==738 for r in prior_review['runs'])
    cpu=normal/'ground46.json'
    write(cpu,dict(passed=True,sourceHashes=plan_record['sourceHashes'],reusedReview=str(review_path),
          reviewSHA256=digest(review_path),evidence=prior_review['historicalRegressionEvidence'],
          runsReused=[r['label'] for r in prior_review['runs']],patchSHA256=prior_review['patchSHA256']))
    client=normal/'client720.json'
    session=load(client)
    run=Path(session['output'])
    images=[]
    for name,h in load(run/'captures.json')['images'].items():
        assert digest(run/name)==h
        images.append(dict(height=720,state=Path(name).stem,path=str(run/name),sha256=h,sourceReceipt=str(client)))
    assert {r['state'] for r in images}=={'standby','at-console'} and session['arrived']
    visual=normal/'visual-review.json'
    write(visual,dict(passed=True,sha256=static['hashes'][exe],images=images,judgement=judgement))
    checks={}
    for name,path,flag in [('focused-native',cpu,'passed'),('normal-entry',client,'normalEntry'),('affected-client-720',client,'arrived')]:
        checks[name]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+flag])
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(visual)))
    desktop = load(previous.parent/'desktop-installation.json')
    assert set(static['hashes'])==set(baseline['hashes'])
    assert {k for k,h in static['hashes'].items() if baseline['hashes'][k]!=h}=={exe,guide}
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    if not (normal/'installed.json').is_file():
        assert digest(Path(desktop['executable']))==desktop['executableSha256']
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'install-authorization.json',0)
        installer=release.playable
        release.DEST = program.parent
        installer.OUT,installer.DEST,installer.paths,installer.OLD=normal,program.parent,release.paths,previous/'installed.json'
        installer.install(752,754)
    installed=load(normal/'installed.json')
    assert installed['installed'] and installed['version']==754 and installed['replaced']==2
    assert installed['hashes']==static['hashes'] and not installed['personalSaveAccessed']
    live=Path(installed['target'])
    rollback=Path(installed['rollback'])
    assert live/game.exe==Path(desktop['executable'])
    for name in (exe,guide):
        assert digest(live/name)==static['hashes'][name]
        assert digest(rollback/name)==digest(Path(baseline['root'])/name)==baseline['hashes'][name]
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    assert not any('753' in p.name or 'K01CargoDeck' in p.name for p in (live/'WayfarerCandidate/Content/Paks').glob('*'))
    record=dict(task='MAIN754',version=754,installed=True,desktopChanged=True,
                executable=str(live/game.exe),executableSha256=static['hashes'][exe],
                links=desktop['links'],shortcutRewritten=False,personalSaveAccessed=False,
                programReceipt=str(normal/'installed.json'),rollback=str(rollback),previousVersion=752,
                rollbackExecutableSha256=desktop['executableSha256'],unchangedContentBaseline=752,
                dispatchEvidence=str(client),floorRevisionInDesktop=False)
    write(out/'desktop-installation.json',record)
    from Workflow.shared_markdown import insert_before
    title='## MAIN754 · 机器人首次派工优化 46'
    note=title+'\n\n桌面普通 Shipping 已接入第 46 项。独立启明港档从 F3 维修派出轮机员，738 步到达右舷诊断台并等待授权。复用既有四趟性能对照。全部资源包沿用 MAIN752，红隼地板第二版留在隔离版。安装、回退与两张实拍见 Starship-Unreal-Lab/Automation/Evidence/RobotDispatch754。'
    insert_before(lab.parent/'Starship-Interior/docs/并行开发.md','## MAIN753-r2 · 红隼货舱通道压筋隔离对照',note,identity=title)
    sys.path.insert(0,str(lab/'Tools/Workflow'))
    from Workflow import versions
    roles={r['role']:r['version'] for r in versions.generate()}
    assert all(roles[k]=='MAIN754' for k in ('桌面快捷方式','本机可玩版')),roles
    print('Desktop MAIN754 verified;',static['hashes'][exe],'; rollback',rollback,flush=True)


if __name__=='__main__':
    if sys.argv[1]=='install':
        install(sys.argv[2])
    else:
        {'stage':stage,'capture':capture}[sys.argv[1]]()
