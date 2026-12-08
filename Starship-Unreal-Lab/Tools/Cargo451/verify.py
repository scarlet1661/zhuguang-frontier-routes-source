"""Compile candidate in existing ordinary NullRHI host. No production or personal saves."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Cargo451'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279'),str(HERE)]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from prepare import build

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    assert read(LAB/'Automation/Evidence/Manufacturing448/normal-r2/acceptance-verified.json')['passed']
    build();hashes=sources();candidate=read(E/'candidate.json')
    for row in candidate['changes']:
        assert sha(HERE/'candidate'/row['path'])==row['sha256']
        if row['baseline']:assert sha(LAB/src/row['path'])==row['baseline']
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes);write(out/'candidate.json',candidate)
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerVessel.h"')
    head=head.replace('{"task","MAIN268"}','{"task","MAIN451"}').replace('processing268-native.json','cargo451-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF451_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.ShipbuildingCandidate=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;')
    headers=['WayfarerShipbuilding.h','WayfarerCargoPresentation.h','WayfarerMechanisms.h','WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h','Engine/GameInstance.h','Engine/World.h','Engine/Engine.h','Engine/OverlapResult.h','Components/TextRenderComponent.h','Misc/ScopeExit.h']
    head='#include <limits>\n'+''.join('#include "'+h+'"\n' for h in headers)+head
    code=(head+(HERE/'native.inl').read_text('utf8')+'\n}\n').encode()
    (out/'harness.cpp').write_bytes(code)
    seed=Path(read(LAB/'Automation/Evidence/Specialization437/native-current.json')['journeyFolder'])/'before-fit.json'
    assert read(seed)['flight']['dock']=='haven'
    write(out/'seed-reference.json',dict(path=str(seed),sha256=sha(seed),personalSave=False))
    report=host/'Automation/Evidence/cargo451-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_cargo451_'+uuid.uuid4().hex)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF451_FIXTURE=str(root),WF451_OUT=str(out),WF451_SEED=str(seed),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    resumed=Path(sys.argv[sys.argv.index('--resume')+1]).resolve() if '--resume' in sys.argv else None
    if resumed:
        assert resumed.is_relative_to((E/'native').resolve()) and read(resumed/'host-restored.json')['passed']
        assert read(resumed/'production-source-hashes.json')==hashes and read(resumed/'candidate.json')==candidate
        assert (resumed/'harness.cpp').read_bytes()==code
        assert read(resumed/'journey.json')['passed'] and read(resumed/'reopen.json')['passed']
        write(out/'reuse.json',dict(reason='Only runner report filename collision corrected; gameplay and completed journey/reopen unchanged',journey=dict(path=str(resumed/'journey.json'),sha256=sha(resumed/'journey.json')),reopen=dict(path=str(resumed/'reopen.json'),sha256=sha(resumed/'reopen.json'))))
    backup=out/'host-rollback' ;backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/src).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/src/p.relative_to(LAB/src)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        for n in ('SourceData/cargo-unity-oracle.json','SourceData/runtime-cargo-bindings.json','SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):changes[host/n]=(LAB/n).read_bytes()
        for row in candidate['changes']:
            p=HERE/'candidate'/row['path'];q=host/src/row['path'];data=p.read_bytes()
            changes[q]=data;times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        cargoAudit=src/'Private/WayfarerCargoAuditCommandlet.cpp'
        audit=(LAB/cargoAudit).read_text('utf-8-sig')
        assert audit.count('UWorld* PreviousWorld=GWorld;')==1 and audit.count('GWorld=PreviousWorld;};')==1
        audit=audit.replace('UWorld* PreviousWorld=GWorld;','const bool PreviousClient=GIsClient;GIsClient=true;UWorld* PreviousWorld=GWorld;').replace('GWorld=PreviousWorld;};','GWorld=PreviousWorld;GIsClient=PreviousClient;};')
        changes[host/cargoAudit]=audit.encode()
        changes[harness]=code
        before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        journal=[]
        for number,(p,data) in enumerate(before.items()):
            name=f'source-before/{number:04d}.bin' if data is not None else None
            if name:b=out/name;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(data)
            journal.append(dict(path=str(p),backup=name,sha256=sha(out/name) if name else None,timestamps=stamps.get(p)))
        write(out/'restore-journal.json',dict(host=str(host),source=journal))
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()];assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,backup/p.name)
        makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():
                assert makefile.resolve().is_relative_to(host.resolve()) and not makefile.is_symlink()
                shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            for phase in (('core',) if resumed else ('journey','reopen','core')):
                env.update(WF451_PHASE=phase)
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,phase,out)
                assert report.is_file(),'Native report missing'
                receipt=out/('core-run.json' if phase=='core' else phase+'.json')
                shutil.copy2(report,receipt);report.unlink();r=read(receipt)
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
                print(phase+' passed',flush=True)
            baseline=read(LAB/'Automation/Evidence/Shipbuilding450/native-current.json')
            assert baseline['passed'] and baseline['productionSourceHashes']==hashes
            basepath=Path(baseline['folder'])/'baseline/core.json'
            old=read(basepath);now=read(out/'core.json')
            def failures(x):return [r['name'] for r in x.get('checks',[]) if not r.get('pass',r.get('passed',False))]
            comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(old[k])) for k,v in now.items()}
            write(out/'core-comparison.json',dict(baseline=str(basepath),sha256=sha(basepath),domains=comparison))
            assert set(old)==set(now) and all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New core failure'
            cargo=host/'Automation/Evidence/cargo-core-verification.json';prior=cargo.read_bytes() if cargo.exists() else None
            try:
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerCargoAudit',*runner.FLAGS],host,env,'k01-oracle',out)
                assert cargo.is_file();shutil.copy2(cargo,out/'k01-oracle.json')
                cargoResult=read(out/'k01-oracle.json')
                assert result in (0,1) and not cargoResult['packingFailures']
                assert all(t['pass'] and t['mismatches']==0 for t in cargoResult['transfers'])
                assert cargoResult['caseFramesVerified'] and cargoResult['meshPresentationVerified'] and cargoResult['contactsMatchVisibility']
                if not cargoResult['passed']:
                    base=read(E/'baseline-current.json');assert base['completed'] and base['productionSourceHashes']==hashes,'Fresh baseline required for aggregate failure'
                    baseFile=Path(base['folder'])/'k01-oracle.json';baseCargo=read(baseFile)
                    assert failures(cargoResult['labelVerification'])==failures(baseCargo['labelVerification']) and cargoResult['mountVerification']==baseCargo['mountVerification'],'New aggregate failure'
                    write(out/'cargo-scope.json',dict(movementPassed=True,aggregatePassed=False,baseline=str(baseFile),baselineSHA=sha(baseFile),unchangedFailures=failures(cargoResult['labelVerification'])))
            finally:
                if prior is None:cargo.unlink(missing_ok=True)
                else:cargo.write_bytes(prior)
        finally:
            for p,data in before.items():
                if data is None:p.unlink(missing_ok=True)
                else:p.write_bytes(data);os.utime(p,ns=stamps[p])
            for p in binaries:
                for attempt in range(20):
                    try:shutil.copy2(backup/p.name,p);break
                    except OSError:
                        if attempt==19:raise
                        time.sleep(.5)
                assert sha(p)==sha(backup/p.name)
            if (out/'prior-Makefile.bin').is_file():shutil.copy2(out/'prior-Makefile.bin',makefile)
            write(out/'host-restored.json',dict(passed=True,binaries={str(p):sha(p) for p in binaries},changedPaths=len(changes)))
    assert hashes==sources()
    write(E/'native-current.json',dict(task='MAIN451',passed=True,folder=str(out),journeyFolder=str(resumed or out),productionSourceHashes=hashes,candidate=candidate,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,limits='NullRHI runtime/asset components and synthetic ship-local tracks; no C03 hull, clearance, playable switch, GPU or desktop claim.'))
    print('Custom cargo/native assets, K01 oracle and independent shipyard save reopened; host restored.',flush=True)
if __name__=='__main__':main()
