"""Release the approved K-01 pump station onto MAIN738 using its reviewed cooked meshes."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(LAB/'Tools/UI298'), str(LAB/'Tools/RockStation613'), str(LAB/'Tools')]
import release
from beacon_distance671 import build
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan
from Workflow.resource_budget import reserve

E = LAB/'Automation/Evidence'
OUT = E/'PumpStation739'
NORMAL = OUT/'normal'
BASE = E/'PumpCore738r3/normal'
REF = E/'PumpTray739'
PROGRAM = LAB/'Builds/Wayfarer-Playable-739/Windows'
PROGRAM_SOURCE = LAB/plan.SOURCE
SOURCE_NAMES = ('WayfarerCabinPresentation.cpp','WayfarerPumpCore737Audit.inl')
POSES = ('pump-ready','pump-withdraw')
read, write, sha = game.read, game.write, game.digest


def verify_assets():
    """Tie every native mesh to its reopened package and exact previously photographed cook."""
    assert sha(REF/'combined/files.json') == plan.PUMP_BUNDLE_739
    combined = read(REF/'combined/files.json')
    rows, cooked = {}, {}
    for name in ('PumpMount739r1','PumpCasing739r1','PumpHandwheel739','PumpFilter739r1','PumpTray739'):
        folder = E/name
        meshes = read(folder/'reopen.json')
        assert meshes == read(folder/'import.json')
        files = read(folder/'bundle/files.json')
        assert not (cooked.keys() & files.keys()) and all(sha(folder/'bundle'/n)==v for n,v in files.items())
        cooked.update(files)
        package_paths = {Path(line.split('"')[3].split('HostProject/',1)[1]).with_suffix('.uasset').as_posix()
                         for line in (folder/'bundle/io.txt').read_text('utf-8-sig').splitlines() if line.strip()}
        source = meshes if 'mesh' in meshes else None
        expected = [source['mesh']] if source else [row['path'] for row in meshes.values()]
        assert package_paths == {'Content'+p[5:]+'.uasset' for p in expected}
        for rel in sorted(package_paths):
            file = Path(rel).name
            if source:
                native, old = folder/'native'/rel, read(folder/'host-restored.json')['sha256']
            elif name=='PumpHandwheel739':
                native, old = game.host/rel, None
            elif name=='PumpFilter739r1':
                native, old = folder/'native'/file, read(folder/'host-restored.json')['originalProjectAssets'][file]
            else:
                native, old = folder/'native'/file, read(folder/'native-ready.json')['stockSHA']
            assert sha(native) == plan.PUMP_739[rel] and rel not in rows
            rows[rel]=(native,old)
    assert cooked==combined and rows.keys()==plan.PUMP_739.keys()
    assert all(sha(REF/'combined'/n)==v for n,v in combined.items())
    return rows


def prepare():
    NORMAL.mkdir(parents=True,exist_ok=True)
    base = read(BASE/'static.json')
    assert base['version']==738 and base['passed'] and not base['testOnly']
    rows = verify_assets()
    backup = OUT/'rollback-editor'
    for rel,(native,old) in rows.items():
        dst = LAB/rel
        actual = sha(dst) if dst.is_file() else None
        if actual not in (plan.PUMP_739[rel],old):
            raise RuntimeError('Unrelated working asset changed: '+rel)
        if old:
            saved=backup/rel
            if not saved.exists():
                assert actual==old
                saved.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(dst,saved)
            assert sha(saved)==old
    game.guard.idle(LAB)
    for rel,(native,old) in rows.items():
        dst=LAB/rel
        if dst.is_file() and sha(dst)==plan.PUMP_739[rel]:
            continue
        dst.parent.mkdir(parents=True,exist_ok=True)
        stage=dst.with_suffix('.stage739')
        assert not stage.exists()
        shutil.copy2(native,stage)
        assert sha(stage)==plan.PUMP_739[rel] and (sha(dst) if dst.is_file() else None)==old
        os.replace(stage,dst)
    write(OUT/'native-assets.json',{'old':{k:v[1] for k,v in rows.items()},'new':plan.PUMP_739})
    paths = [PROGRAM_SOURCE/'WayfarerRuntime/Private'/n for n in SOURCE_NAMES]
    paths += [LAB/n for n in plan.PUMP_739]
    paths += [Path(__file__),Path(game.__file__),Path(plan.__file__),Path(release.playable.__file__)]
    refs = read(E/'RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    pins = {n:path for n,path in refs.items() if sha(PROGRAM_SOURCE/n)!=base['sourceHashes'][n]}
    scope=plan.create(paths,task='MAIN739',publish=True,baseline=BASE/'static.json',baseline_sources=pins,
        scope_review='Seven reopened cosmetic meshes, original pump and core repair actions, one pipe-fixed gland and wheel on the existing valve pivot. Compare the service and exchange views. Preserve the other six pending workspace sources at MAIN738.')
    assert {Path(n).name for n in scope['sourceDelta']}==set(SOURCE_NAMES) and not scope['fullRegression']
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in POSES])
    acceptance.freeze(NORMAL,739)


def compile_and_stage():
    scope=read(NORMAL/'acceptance-plan.json')
    lock=acceptance.freeze(NORMAL,739)
    target=OUT/'shipping-build'
    if not (target/'build.json').is_file():
        pins={k:LAB/v for k,v in scope['options']['baseline_sources'].items()}
        with reserve('build'):
            build(target,739,isolated_sources=pins)
    receipt=read(target/'build.json')
    assert receipt['sourceHashes']==scope['sourceHashes'] and receipt['ordinarySources'] and receipt['hostRestored']
    old=read(BASE/'static.json')
    sources={n:(Path(old['root'])/n,v) for n,v in old['hashes'].items()}
    guide='开始游玩.txt'
    text=sources[guide][0].read_bytes()
    assert text.count(b'MAIN738')==1
    (NORMAL/guide).write_bytes(text.replace(b'MAIN738',b'MAIN739'))
    sources[guide]=(NORMAL/guide,sha(NORMAL/guide))
    binary=target/receipt['binary']
    sources[game.exe.as_posix()]=(binary,receipt['sha256'])
    combined=read(REF/'combined/files.json')
    assert sha(REF/'combined/files.json')==plan.PUMP_BUNDLE_739
    for n,v in combined.items():
        rel='WayfarerCandidate/Content/Paks/'+n
        assert Path(n).name==n and rel not in sources
        sources[rel]=(REF/'combined'/n,v)
    for n,(src,v) in sources.items():
        dst=PROGRAM/n
        assert dst.resolve().is_relative_to(PROGRAM.resolve()) and not {'playerdata','saved','userdir'}.intersection(x.lower() for x in Path(n).parts)
        if not dst.exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
        assert sha(dst)==v,n
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==sources.keys()
    write(NORMAL/'static.json',dict(old,version=739,root=str(PROGRAM),exe=str(PROGRAM/game.exe),launcher=str(PROGRAM/'逐光.exe'),
          hashes={k:v for k,(_,v) in sources.items()},sourceHashes=receipt['sourceHashes']))
    write(NORMAL/'plan.json',dict(version=739,testOnly=False,hostRestored=True,normalExecutableSHA=receipt['sha256'],acceptancePlanSHA256=lock['planSHA256']))


def photograph(h):
    folder=NORMAL/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('PumpCore737',base_version=739,base_content_only=True,folder=folder,height=h,
                     seed=REF/str(h)/'crew-seed.json',fixed_step=True)


def verify_runs():
    from PIL import Image,ImageChops,ImageStat
    scope=read(NORMAL/'acceptance-plan.json')
    expected=read(NORMAL/'plan.json')['normalExecutableSHA']
    images,measurements=[],{}
    for h in (720,1080):
        folder=NORMAL/'shipping'/str(h)
        cap,phase,safety=[read(folder/f) for f in ('captures.json','phase-110.json','client-safety.json')]
        assert not cap['testOnly'] and cap['clientSha256']==expected and safety['exitCode']==safety['windows']==safety['endpoints']==0
        assert phase['passed'] and phase['actualPackagedClient'] and not any(phase[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
        metrics=phase['presentationMetrics']
        assert metrics['normalEntry'] and metrics['passed']
        checks={c['name'] for c in phase['checks'] if c['pass']}
        assert {'C02 production wheel and pipe gland are installed','C02 wheel turns 45 degrees and gland stays on the pipe',
                'retest restores circulation and repeated input cannot bill twice'}<=checks
        reference=REF/str(h)
        assert sha(reference/'crew-seed.json')==sha(folder/'crew-seed.json')
        def installations(path): return [r for r in read(path)['economy']['ledger'] if r.get('kind')=='pump_install']
        assert read(folder/'repaired.json')['voyage']['resolved'] and installations(folder/'repaired.json')==installations(reference/'repaired.json')
        assert len(installations(folder/'repaired.json'))==len(installations(folder/'crew-seed.json'))+1
        old=read(reference/'captures.json')
        assert cap['samples']==[r for r in old['samples'] if Path(r['file']).stem in POSES]
        report=NORMAL/f'client{h}.json'
        measurements[str(h)]={}
        for n,v in cap['images'].items():
            assert sha(folder/n)==v and sha(reference/n)==old['images'][n]
            images.append(dict(height=h,state=Path(n).stem,path=str(folder/n),sha256=v,sourceReceipt=str(report)))
            with Image.open(folder/n) as a, Image.open(reference/n) as b:
                assert a.size==b.size==(h*16//9,h)
                roi=(477,313,967,720) if n=='pump-ready.png' else (659,204,1151,615)
                box=tuple(round(x*h/720) for x in roi)
                delta=ImageChops.difference(a.convert('RGB').crop(box),b.convert('RGB').crop(box))
                measurements[str(h)][n]=dict(original=old['images'][n],crop=box,meanAbsoluteRGB=ImageStat.Stat(delta).mean)
        write(report,dict(passed=True,normalEntry=True,sha256=expected,pid=None,output=str(folder),resolution=[h*16//9,h],
            nativeWindows=0,osInput=False,personalSaveAccessed=False,testOnly=False,repairCompleted=True,
            pumpInstallEntriesAdded=1,wheelDegrees=45,fixedGland=True,phaseSHA=sha(folder/'phase-110.json')))
    write(NORMAL/'photo-comparison.json',measurements)
    tests=['test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
           'test_acceptance.ReleaseGate.test_old_client','test_acceptance.ReleaseGate.test_failed_assertion']
    result=subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],cwd=LAB/'Tools/Workflow',capture_output=True,
                          check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/'workflow-tests.log').write_bytes(result.stdout+result.stderr)
    write(NORMAL/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],logSHA=sha(NORMAL/'workflow-tests.log')))
    write(NORMAL/'audit.json',dict(passed=True,sourceHashes=scope['sourceHashes'],rejectedStaleClientAndFailedAssertions=True,tests=tests[1:]))
    verify_assets()
    assert all(sha(LAB/k)==v for k,v in plan.PUMP_739.items())
    write(NORMAL/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],nativeMeshes=plan.PUMP_739,
          approvedBundle=plan.PUMP_BUNDLE_739,compiledBuildSHA=sha(OUT/'shipping-build/build.json'),wheelBoundInNormalEntry=True))
    write(NORMAL/'visual-review.json',dict(passed=True,sha256=expected,images=images,comparison=str(NORMAL/'photo-comparison.json'),
          baseline=str(REF/'review.json'),views='Original K-01 service position and withdrawal close-up, same seed, installed five asset groups.'))
    routing={'workflow-tests':'workflow','audit-negative':'audit','focused-native':'native',
             'normal-entry':'client720','affected-client-720':'client720','affected-client-1080':'client1080'}
    checks={}
    for name in scope['requiredChecks']:
        p=NORMAL/(routing[name]+'.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/normalEntry' if name=='normal-entry' else '/passed'])
    write(NORMAL/'acceptance.json',dict(planSHA256=sha(NORMAL/'acceptance-plan.json'),visualReview=str(NORMAL/'visual-review.json'),checks=checks))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,739))


def install():
    old=read(BASE.parent/'desktop-installation.json')
    assert old['version']==738 and all(sha(Path(i['path']))==i['sha256'] for i in old['links'])
    if not (NORMAL/'installed.json').is_file():
        subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/planned_release.py'),'install','--version','739',
                        '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')],check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    current=read(NORMAL/'installed.json')
    assert current['installed'] and current['version']==739 and not current['personalSaveAccessed']
    assert all(sha(Path(current['target'])/n)==v for n,v in read(NORMAL/'static.json')['hashes'].items())
    assert all(sha(Path(current['rollback'])/n)==v for n,v in read(BASE/'static.json')['hashes'].items())
    assert all(sha(Path(i['path']))==i['sha256'] for i in old['links'])
    exe=Path(old['executable'])
    assert exe==Path(current['target'])/game.exe and sha(exe)==read(NORMAL/'plan.json')['normalExecutableSHA']
    write(OUT/'desktop-installation.json',dict(old,task='MAIN739',version=739,executableSha256=sha(exe),
          priorReceipt=str(BASE/'installed.json'),programReceipt=str(NORMAL/'installed.json'),rollback=current['rollback'],
          meshCount=7,bundles=5))
    subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/versions.py')],check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    entries=read(E/'Workflow290/versions.json')['entries']
    assert all(any(e['role']==role and e['version']=='MAIN739' for e in entries) for role in ('桌面快捷方式','本机可玩版'))


if __name__=='__main__':
    observe_stop_request()
    for action in sys.argv[1:]:
        if action in ('720','1080'):
            photograph(int(action))
        else:
            {'prepare':prepare,'build':compile_and_stage,'review':verify_runs,'install':install}[action]()
