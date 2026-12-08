"""Stage MAIN722 content with the ordinary dispatch executable and check its real entry points."""
import os
import sys
import shutil
import tempfile
import uuid
from pathlib import Path
from dispatch import game, lab, observe_stop_request, out, seed
import release
from Workflow import acceptance

base = out / 'normal'
normal = out.parent / 'RobotDispatch723/normal-r1'
compiled_dir = normal.parent / 'shipping-build-r1'
program = lab / 'Builds/Wayfarer-Playable-723/Windows'


def stage():
    lock = acceptance.freeze(normal, 723)
    build = game.read(compiled_dir / 'build.json')
    prior = game.read(base / 'static.json')
    assert build['ordinarySources'] and build['hostRestored']
    plan = game.read(normal / 'acceptance-plan.json')
    assert build['sourceHashes'] == plan['sourceHashes']
    assert {k for k,v in prior['sourceHashes'].items() if v != build['sourceHashes'][k]} == {'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp'}
    hashes = {}
    for name, expected in prior['hashes'].items():
        src = Path(prior['root']) / name
        assert game.digest(src) == expected, name
        if name == game.exe.as_posix():
            src, expected = compiled_dir / build['binary'], build['sha256']
        if name == '开始游玩.txt':
            raw = src.read_bytes()
            assert raw.count(b'MAIN722') == 1
            src = normal / name
            if not src.exists(): src.write_bytes(raw.replace(b'MAIN722', b'MAIN723'))
            assert src.read_bytes() == raw.replace(b'MAIN722', b'MAIN723')
            expected = game.digest(src)
        assert game.digest(src) == expected
        dest = program / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists(): os.link(src, dest)
        assert game.digest(dest) == expected, name
        hashes[name] = expected
    assert set(hashes) == {p.relative_to(program).as_posix() for p in program.rglob('*') if p.is_file()}
    game.write(normal/'static.json', dict(prior, version=723, root=str(program), exe=str(program/game.exe), launcher=str(program/'逐光.exe'), hashes=hashes, sourceHashes=build['sourceHashes']))
    game.write(normal/'plan.json', dict(version=723, testOnly=False, hostRestored=True, normalExecutableSHA=build['sha256'], acceptancePlanSHA256=lock['planSHA256']))


def captures():
    ref = game.read(base/'shipping/720/phase-104.json')['presentationMetrics']
    for h in (720,1080):
        folder = normal/'shipping'/str(h)
        if not (folder/'captures.json').exists():
            game.capture('RobotDispatch722',folder=folder,height=h,seed=seed,base_version=723,base_content_only=True)
        snap = game.read(folder/'phase-104.json')
        m = snap['presentationMetrics']
        shots = game.read(folder/'captures.json')
        safety = game.read(folder/'client-safety.json')
        assert snap['passed'] and snap['actualPackagedClient'] and m['normalEntry'] and m['arrived']
        assert (m['arrivalTicks'],m['feet']) == (ref['arrivalTicks'],ref['feet'])
        assert [(s['file'],s['atStation']) for s in m['samples']] == [('standby.png',False),('at-console.png',True)]
        assert shots['clientSha256']==game.digest(program/game.exe) and not shots['testOnly']
        assert game.digest(folder/'crew-seed.json') == game.digest(seed)
        assert safety['windows']==safety['endpoints']==safety['exitCode']==0 and not snap['personalSaveAccessed'] and not snap['osInput']
        game.write(normal/f'client{h}.json',dict(passed=True, sha256=shots['clientSha256'], pid=None, resolution=[h*16//9,h], normalEntry=True, nativeWindows=safety['windows'], personalSaveAccessed=snap['personalSaveAccessed'], osInput=snap['osInput'], output=str(folder), testOnly=False, dispatchFrameMs=m['dispatchFrameMs'], arrivalTicks=m['arrivalTicks'], feet=m['feet']))
        print(h,m['dispatchFrameMs'],m['feet'], flush=True)


def freight():
    """Four real client processes share only this run's audit save."""
    directory = normal/'freight'
    directory.mkdir(exist_ok=True)
    identity = game.digest(program/game.exe)
    static = game.read(normal/'static.json')
    with tempfile.TemporaryDirectory(prefix='Dispatch723-flow-',dir=lab/'Builds') as tmp:
        clone = Path(tmp)
        for name, digest in static['hashes'].items():
            if len(Path(name).parts)==1: continue
            src = program/name
            assert game.digest(src)==digest
            dest = clone/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dest)
        key = uuid.uuid4().hex
        fixture = clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+key)
        fixture.mkdir(parents=True)
        for phase in range(4):
            prefix = f'phase-{phase}'
            args = [str(clone/game.exe),'-WayfarerPackageAudit','-WayfarerAuditId='+key,
                    '-WayfarerAuditPhase='+str(phase),'-UserDir='+str(fixture/'UserData'),'-RenderOffScreen',
                    '-windowed','-ForceRes','-ResX=1920','-ResY=1080','-unattended','-nosplash','-nosound',
                    '-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver']
            try:
                game.run_tool(args,clone,prefix,directory)
            finally:
                for suffix in ('json','png'):
                    f=fixture/(prefix+'.'+suffix)
                    if f.is_file(): shutil.copy2(f,directory/f.name)
            snap=game.read(directory/(prefix+'.json'))
            assert snap['passed'] and snap['actualPackagedClient'] and all(row['pass'] for row in snap['checks']), [row['name'] for row in snap['checks'] if not row['pass']]
            assert not any(snap[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        checks=[[r['name'] for r in game.read(directory/f'phase-{i}.json')['checks']] for i in range(4)]
        assert 'real client locked save blocks departure without altering campaign' in checks[0]
        assert 'real client retries checkpoint after storage unlock' in checks[0]
        assert 'leaving helm retains automatic navigation' in checks[1]
        assert all('new process restored exact committed cargo, balance, upgrades and voyage' in group for group in checks[1:])
        assert game.read(directory/'phase-3.json')['stage']=='settled'
        game.write(normal/'checked-flow.json',dict(passed=True, sha256=identity, pid=None, personalSaveAccessed=False,
                   osInput=False,nativeWindows=0,output=str(directory),transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))


def verify():
    checks = {}
    images = []
    def use(name, receipt, flag):
        checks[name] = dict(receipt=str(receipt),sha256=game.digest(receipt),assertions=['/'+flag])
    def image(h, state, file, receipt):
        images.append(dict(height=h,state=state,path=str(file),sha256=game.digest(file),sourceReceipt=str(receipt)))
    native = max((normal.parent/'native').glob('*/result.json'))
    result = game.read(native)
    assert result['passed'] and result['exitCode']==0 and result['reportSHA']==game.digest(native.parent/'client-integration.json')
    use('full-native',native,'passed')
    for h in (720,1080):
        rec = normal/f'client{h}.json'
        use(f'affected-client-{h}',rec,'passed')
        if h==720: use('normal-entry',rec,'normalEntry')
        directory = Path(game.read(rec)['output'])
        for name,d in game.read(directory/'captures.json')['images'].items():
            assert game.digest(directory/name)==d
            image(h,Path(name).stem,directory/name,rec)
    rec=normal/'checked-flow.json'
    for name,flag in [('transaction-recovery','transactionRecovery'),('flight-handoff','flightHandoff'),('cross-process-freight','crossProcessFreight')]:
        use(name,rec,flag)
    for i in range(4):
        image(1080,f'phase-{i}',normal/'freight'/f'phase-{i}.png',rec)
    decision = game.read(normal/'image-inspection.json')
    assert decision['passed'] and decision['images']=={i['path']:i['sha256'] for i in images}
    review = normal/'visual-review.json'
    game.write(review,dict(passed=True,sha256=game.digest(program/game.exe),images=images,judgement=decision['judgement']))
    game.write(normal/'acceptance.json',dict(planSHA256=game.digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(review)))
    game.write(normal/'acceptance-verified.json',acceptance.verify(normal,723))


def record_desktop():
    receipt = game.read(normal/'installed.json')
    previous = game.read(out/'desktop-installation.json')
    assert receipt['version']==723 and receipt['installed'] and not receipt['personalSaveAccessed']
    live = Path(receipt['target'])/game.exe
    digest = game.digest(live)
    assert digest == game.read(normal/'acceptance-verified.json')['exeSHA256']
    assert all(game.digest(Path(link['path']))==link['sha256'] for link in previous['links'])
    rollback = Path(receipt['rollback'])
    assert game.digest(rollback/game.exe)==previous['executableSha256']
    game.write(normal.parent/'desktop-installation.json',dict(previous,version=723,task='MAIN723',
               executable=str(live),executableSha256=digest,rollback=str(rollback),installed=True))


if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1]=='stage': stage()
    elif sys.argv[1]=='capture': captures()
    elif sys.argv[1]=='flow':
        freight()
    elif sys.argv[1]=='native':
        import bridge_native
        from Workflow.resource_budget import reserve
        # Later desktop patches carry these raw mesh dependencies separately from the original cook.
        import re
        assets=set()
        tables = [lab/'Content/World428/Data/assembly.json',lab/'Content/World428/Data/environment571.json',
                  lab/'Content/Industrial495/Data/assembly.json',lab/'Content/Vessels/C03/bindings.json']
        for table in tables:
            for ref in re.findall(r'"(/Game/[^"]+)"',table.read_text('utf-8-sig')):
                rel=Path('Content')/(ref[6:].split('.')[0]+'.uasset')
                if not (release.HOST/rel).exists() and (lab/rel).is_file(): assets.add(lab/rel)
        prior=next((f for f in sorted((normal.parent/'native').glob('*/ubt.log'),reverse=True)
                    if 'Result: Succeeded' in f.read_text('utf-8',errors='replace')),None)
        with reserve('build'):
            raise SystemExit(bridge_native.main(normal.parent, version=723, normal_dir=normal.name,
                                 compile_editor=prior is None,editor_receipt=prior,extra_files=sorted(assets)))
    elif sys.argv[1]=='verify': verify()
    elif sys.argv[1]=='desktop-receipt': record_desktop()
    else: raise SystemExit('stage | capture | flow | native | verify | desktop-receipt')
