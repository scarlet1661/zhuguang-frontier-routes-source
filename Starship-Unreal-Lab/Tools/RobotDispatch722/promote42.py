"""Publish the reviewed 42 executable with the installed MAIN728 content."""
import os
import shutil
import sys
from pathlib import Path

from dispatch import game, lab, release, src
from Workflow import acceptance, plan
from Workflow.builds import digest, load, write
from Workflow.shared_markdown import insert_before

evidence = lab/'Automation/Evidence'
previous = evidence/'ServiceSillR3/normal'
out = evidence/'RobotDispatch729'
normal = out/'normal'
program = lab/'Builds/Wayfarer-Playable-729/Windows'
delivery, = (lab.parent/'交付包/Antigravity-逐光美术').glob('42-MAIN727*')
exe = game.exe.as_posix()
exe_sha = '9a3e89a6965afe772955dfeb9b7672db120e6b318b0871a2806b6128448f93e0'


def dispatch_evidence():
    raw = normal/'dispatch42'
    raw.mkdir(parents=True, exist_ok=True)
    reports = []
    for label, sha in [('orig','0e925924b8dd6792043da0a75dc5b2c74f309e7bf6ec0f1d79cc53def009468d'),
                       ('opt40_41','32abcac58d8ea382399c346754be4733262855f58438cf676351cd3cfa528a17')]:
        path = delivery/'raw'/f'main727_{label}_r1.json'
        assert digest(path)==sha
        shutil.copyfile(path,raw/path.name)
        report = load(raw/path.name)
        assert report['passed'] and report['actualPackagedClient'] and all(c['pass'] for c in report['checks'])
        assert not any(report[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        reports.append(report)
    old, new = reports
    first, last = [r['presentationMetrics'] for r in reports]
    assert old['_runner']['exeSha256']==load(previous/'static.json')['hashes'][exe]
    assert new['_runner']['exeSha256']==exe_sha==digest(delivery/'candidate'/Path(exe).name)
    assert old['_runner']['seedSha256']==new['_runner']['seedSha256']
    assert last['normalEntry'] and last['arrived'] and last['arrivalTicks']==first['arrivalTicks']==738
    assert first['feet']==last['feet'] and last['dispatchFrameMs']<first['dispatchFrameMs']
    write(normal/'client720.json',dict(passed=True,sha256=exe_sha,normalEntry=True,pid=None,
          nativeWindows=0,osInput=False,personalSaveAccessed=False,resolution=[1280,720],
          output=str(raw),report=str(raw/'main727_opt40_41_r1.json'),evidenceReused=True))


def stage(host_src):
    old = load(previous/'static.json')
    accepted = load(previous.parent/'desktop-installation.json')
    assert all(digest(Path(link['path']))==link['sha256'] for link in accepted['links'])
    pins = load(evidence/'RobotDispatch723/normal-r1/acceptance-plan.json')['options']['baseline_sources']
    pins = {k:v for k,v in pins.items() if digest(src/k)!=old['sourceHashes'][k]}
    current = plan.source_hashes()
    for key, path in pins.items():
        current[key] = digest(lab/path)
    for key, sha in plan.DISPATCH_729.items():
        assert digest(host_src/key)==sha and current[key] in (sha,old['sourceHashes'][key])
        current[key]=old['sourceHashes'][key]
    assert current==old['sourceHashes']
    for key, sha in plan.DISPATCH_729.items():
        target=src/key
        if digest(target)==sha:
            continue
        temp=target.with_suffix('.stage729')
        shutil.copyfile(host_src/key,temp)
        assert digest(temp)==sha and digest(target)==old['sourceHashes'][key]
        os.replace(temp,target)
    p=plan.create([src/n for n in plan.DISPATCH_729],task='MAIN729',publish=True,baseline=previous/'static.json',
                  baseline_sources=pins,scope_review='Exact dispatch 42 normal binary, two wheel-support search files; all MAIN728 cooked assets and profile arguments retained. Reuse the direct dispatch and threshold evidence.')
    assert p['configHashes']==load(previous/'acceptance-plan.json')['configHashes']
    write(normal/'acceptance-plan.json',p)
    review=load(previous/'visual-review.json')
    write(normal/'capture-plan.json',[dict(height=r['height'],state=r['state']) for r in review['images']])
    lock=acceptance.freeze(normal,729)
    guide='开始游玩.txt'
    text=(Path(old['root'])/guide).read_bytes()
    assert text.count(b'MAIN728')==1
    (normal/guide).write_bytes(text.replace(b'MAIN728',b'MAIN729'))
    hashes=dict(old['hashes'])
    for name in hashes:
        source=Path(old['root'])/name
        if name==exe:
            source=delivery/'candidate'/Path(exe).name
            hashes[name]=exe_sha
        if name==guide:
            source=normal/guide
            hashes[name]=digest(source)
        dest=program/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            if name in (exe,guide):
                shutil.copyfile(source,dest)
            else:
                os.link(source,dest)
        assert digest(dest)==hashes[name],name
    write(normal/'static.json',dict(old,version=729,root=str(program),exe=str(program/exe),
          launcher=str(program/'逐光.exe'),hashes=hashes,sourceHashes=p['sourceHashes']))
    write(normal/'plan.json',dict(version=729,testOnly=False,hostRestored=True,normalExecutableSHA=exe_sha,acceptancePlanSHA256=lock['planSHA256']))
    write(normal/'visual-review.json',dict(review,sha256=exe_sha,reuse='MAIN728 R3 threshold captures; identical asset containers.'))
    native=normal/'dispatch-check.json'
    write(native,dict(passed=True,sourceHashes=p['sourceHashes'],rawReports=str(normal/'dispatch42'),
          arrivalTicks=738,visualAssetsChanged=False,desktopBaseline=728))
    checks={}
    for name,file,field in [('normal-entry',normal/'client720.json','normalEntry'),('focused-native',native,'passed'),
                            ('affected-client-720',previous/'observer720.json','passed')]:
        checks[name]=dict(receipt=str(file),sha256=digest(file),assertions=['/'+field])
    write(normal/'acceptance.json',dict(planSHA256=lock['planSHA256'],checks=checks,visualReview=str(normal/'visual-review.json')))


def main():
    assert not (lab/'Automation/stop-shipping-acceptance').exists()
    desktop=load(previous.parent/'desktop-installation.json')
    if not (normal/'installed.json').exists():
        assert digest(Path(desktop['executable']))==desktop['executableSha256']
        dispatch_evidence()
        stage(Path(sys.argv[1]))
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,previous/'installed.json'
        client.install(728,729)
    record=load(normal/'installed.json')
    assert record['version']==729 and record['replaced']==2 and digest(Path(desktop['executable']))==exe_sha
    assert digest(Path(record['rollback'])/exe)==desktop['executableSha256']
    assert all(digest(Path(record['target'])/'WayfarerCandidate/Content/Paks'/k)==v for k,v in desktop['installedContainers'].items())
    assert all(digest(Path(link['path']))==link['sha256'] for link in desktop['links'])
    write(out/'desktop-installation.json',dict(desktop,version=729,task='MAIN729',executableSha256=exe_sha,rollback=record['rollback']))
    title='## MAIN729 · 机器人首次派工优化 42'
    for doc in (lab/'Docs/ArtRequests.md',lab.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(doc,'## MAIN728 · 红隼维修区门槛第三版',title+'\n\n第 42 项普通客户端已接入。沿用 MAIN728 第三版门槛和存档入口。首次派工同档 591.59 → 308.96 ms，两版均 738 步到岗。回执见 Automation/Evidence/RobotDispatch729。Claude 继续货箱端面，Gemini 分析点击耗时。',identity=title)
    sys.path.insert(0,str(lab/'Tools/Workflow'))
    from Workflow import versions
    roles={r['role']:r['version'] for r in versions.generate()}
    assert all(roles[k]=='MAIN729' for k in ('桌面快捷方式','本机可玩版')),roles
    print('MAIN729 live; executable, R3 bundle, shortcuts and rollback verified.')


if __name__=='__main__':
    main()
