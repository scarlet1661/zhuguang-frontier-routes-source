"""Check the player-copy release in the ordinary client using isolated campaign saves."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

LAB = Path(__file__).resolve().parents[2]
TOOLS = LAB / 'Tools'
sys.path[:0] = [str(TOOLS/'UI298'), str(TOOLS/'RockStation613'), str(TOOLS)]
import release  # Load the packaging module before its sibling tools add import paths.
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan

FIRST = LAB/'Automation/Evidence/InterfaceCopy747'
OUT = FIRST.with_name('InterfaceCopy747r2')
BASE = OUT.parent/'LockerDisplay746/normal-r1'
NORMAL = OUT/'normal'
PROGRAM = LAB/'Builds/Wayfarer-Playable-747/Windows'
SRC = LAB/'Plugins/WayfarerRuntime/Source'
read, write, sha = game.read, game.write, game.digest
SHOTS = {
    'market': tuple('parts-'+n for n in ('accepted','away','ready','collected','sell','sold','remainder','ledger')),
    'locker': ('locker-closed','locker-open-stock','locker-retry','locker-open-issued'),
    'reload': (),
}


def stage():
    old = read(BASE/'static.json')
    built = read(OUT/'shipping-build/build.json')
    assert built['ordinarySources'] and built['hostRestored'] and built['baseContent']==746
    sources = built['sourceHashes']
    pins = read(BASE/'acceptance-plan.json')['options']['baseline_sources']
    paths = [SRC/k for k,v in sources.items() if old['sourceHashes'].get(k)!=v]
    paths += [Path(__file__), Path(__file__).with_name('finish.py'), TOOLS/'PumpCore737/native_check.py']
    scope = plan.create(paths, task='MAIN747', publish=True, baseline=BASE/'static.json',
                        baseline_sources=pins, surfaces=4,
                        scope_review='Remove repeated player text in market and station workbenches, navigation, interior HUD and device readouts. Exercise an actual sale, inventory cost, C-02 refused issue, retry, flight and reload. Reuse the complete MAIN746 content manifest.')
    assert sources==scope['sourceHashes']
    NORMAL.mkdir(exist_ok=True,parents=True)
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=state) for h in (720,1080) for shots in SHOTS.values() for state in shots])
    lock = acceptance.freeze(NORMAL,747)
    guide = '开始游玩.txt'
    binary = OUT/'shipping-build'/built['binary']
    assert sha(binary)==built['sha256']
    original = Path(old['root'])
    data = (original/guide).read_bytes()
    assert data.count(b'MAIN746')==1
    (NORMAL/guide).write_bytes(data.replace(b'MAIN746',b'MAIN747'))
    override = {guide:NORMAL/guide, game.exe.as_posix():binary}
    hashes = {}
    for name,prior in old['hashes'].items():
        dst = PROGRAM/name
        assert dst.resolve().is_relative_to(PROGRAM.resolve()) and not dst.is_symlink()
        assert not {'saved','playerdata','userdir'} & {x.lower() for x in Path(name).parts}
        src = override.get(name,original/name)
        digest = sha(src) if name in override else prior
        assert sha(src)==digest
        dst.parent.mkdir(exist_ok=True,parents=True)
        if name==game.exe.as_posix() and dst.is_file() and sha(dst)!=digest:
            first = read(FIRST/'shipping-build/build.json')
            assert dst.samefile(FIRST/'shipping-build'/first['binary']) and sha(dst)==first['sha256']
            assert dst.resolve().is_relative_to((LAB/'Builds/Wayfarer-Playable-747/Windows').resolve())
            temp = dst.with_suffix('.new')
            assert not temp.exists()
            os.link(src,temp)
            os.replace(temp,dst)
        elif not dst.exists():
            os.link(src,dst)
        assert sha(dst)==digest,name
        hashes[name]=digest
    assert set(hashes)=={p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}
    write(NORMAL/'static.json',dict(old, version=747, root=str(PROGRAM),exe=str(PROGRAM/game.exe),
          launcher=str(PROGRAM/'逐光.exe'), hashes=hashes, sourceHashes=sources))
    write(NORMAL/'plan.json',dict(version=747,testOnly=False,hostRestored=True,normalExecutableSHA=built['sha256'],
          acceptancePlanSHA256=lock['planSHA256'],cookManifestSHA256=read(BASE/'plan.json')['cookManifestSHA256']))
    print('Planned',scope['requiredChecks'],flush=True)


def capture(family,height):
    observe_stop_request()
    phase = 91 if family=='market' else 110
    static = read(NORMAL/'static.json')
    folder = OUT/'shipping'/str(height)/family
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/'captures.json').is_file():
        old=read(folder/'captures.json')
        assert old['clientSha256']==static['hashes'][game.exe.as_posix()]
        assert all(sha(folder/n)==d for n,d in old['images'].items())
        return
    seed = (OUT.parent/'Parts349/accepted-main348.json' if family=='market' else
            OUT.parent/'LockerDisplay746/normal/shipping'/str(height)/'crew-seed.json' if family=='locker' else
            OUT/'shipping'/str(height)/'locker/campaign-unreal.json')
    if family=='market': assert sha(seed)=='695e2978d025bbdb6889c6b108a73d9bc284ff3a6b98d8d3257722d3047cc046'
    assert seed.resolve().is_relative_to((LAB/'Automation/Evidence').resolve())
    with tempfile.TemporaryDirectory(prefix='UI747-',dir=LAB/'Builds') as temp:
        clone = Path(temp)
        for name,digest in static['hashes'].items():
            rel=Path(name)
            if len(rel.parts)==1: continue
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdir'} & {s.lower() for s in rel.parts}
            src=PROGRAM/rel
            assert sha(src)==digest,name
            dest=clone/rel
            dest.parent.mkdir(exist_ok=True,parents=True)
            os.link(src,dest)
        tag=uuid.uuid4().hex
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+tag)
        userdir=fixture/'UserData'
        config=userdir/'Saved/Config/Windows'
        config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        target=fixture/('crew-seed.json' if family=='locker' else 'campaign-unreal.json')
        shutil.copyfile(seed,target)
        assert sha(target)==sha(seed)
        args = [str(clone/game.exe),'-WayfarerPackageAudit','-WayfarerAuditId='+tag,
                '-WayfarerAuditPhase='+str(phase),'-UserDir='+str(userdir),'-RenderOffScreen','-windowed',
                '-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}','-unattended','-nosplash','-nosound',
                '-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-UseFixedTimeStep','-FPS=60']
        if family=='locker': args+=['-WayfarerPumpCore737','-WayfarerLockerDisplay746']
        if family=='reload': args+=['-WayfarerPumpCore737Restore','-WayfarerLockerDisplay746Restore']
        try:
            game.run_tool(args,clone,'client',folder)
        finally:
            for p in fixture.iterdir():
                if p.is_file() and p.suffix in ('.png','.json'): shutil.copy2(p,folder/p.name)
            for p in (userdir/'Saved/Logs').glob('*.log'): shutil.copy2(p,folder/p.name)
    d=read(folder/f'phase-{phase}.json')
    safe=read(folder/'client-safety.json')
    assert d['actualPackagedClient'] and d['passed'] and all(c['pass'] for c in d['checks'])
    assert not any(d[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    assert safe['exitCode']==safe['windows']==safe['endpoints']==0
    names={s+'.png' for s in SHOTS[family]}
    assert names=={p.name for p in folder.glob('*.png')},names
    m=d['presentationMetrics']
    if family=='market':
        assert m['passed'] and m['ledgerCost']==606 and m['credits']==3609 and m['saleProceeds']==54
        sold=next(row for row in m['images'] if row['file']=='parts-sold.png')
        remainder=next(row for row in m['images'] if row['file']=='parts-remainder.png')
        assert sold['units']==3 and sold['credits']==3609
        assert all('运费另计' not in line for row in m['images'] for line in row['texts'])
        assert '剩余持货成本' in sold['texts'] and '应收' in remainder['texts'] and '本批成本' in remainder['texts']
        assert '卖出' not in remainder['texts'] and not any('卖出1 U 工程配件' in t for t in remainder['texts'])
    else:
        assert m['passed'] and m['normalEntry']
        state=m['currentState']
        assert state['spare'] and sum(r['kind']=='pump_issue' for r in state['economy']['ledger'])==1
        if family=='locker':
            assert [s['rackVisible'] for s in m['samples']]==[True,True,False]
            assert any('refus' in c['name'].lower() and c['pass'] for c in d['checks'])
        else:
            a=read(OUT/'shipping'/str(height)/'locker/phase-110.json')['presentationMetrics']['currentState']
            assert all(state[k]==a[k] for k in ('credits','spare','economy','contract_terms','secured','loaded'))
    write(folder/'captures.json',dict(testOnly=False,clientSha256=static['hashes'][game.exe.as_posix()],
          seed=str(seed),seedSHA256=sha(seed),phase=phase,images={n:sha(folder/n) for n in sorted(names)}))
    print(family,height,'passed',flush=True)


if __name__=='__main__':
    if sys.argv[1]=='stage': stage()
    elif sys.argv[1]=='capture':
        for item in sys.argv[2:]:
            family,height=item.split(':')
            capture(family,int(height))
    elif sys.argv[1]=='native':
        sys.path.insert(0,str(TOOLS/'PumpCore737'))
        import native_check
        native_check.HOST = Path(tempfile.gettempdir())/'WayfarerCopy747Verify'
        sys.exit(native_check.verify(release_dir=NORMAL))

