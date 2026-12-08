"""Full native cold-freight voyage; reuse the MAIN470 isolated overlay."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;CAND=L/'Tools/Cold470';E=L/'Automation/Evidence/Cold470'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/World279')]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=L/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    hashes=sources();write(out/'source-hashes.json',hashes)
    write(E/'test-plan.json',create(['Tools/Cold470/verify.py','Tools/Cold470/limits.inl',*[str((CAND/'candidate'/x['path']).relative_to(L)) for x in read(CAND/'overlay.json')['files']]],task='MAIN470',test_only=True,impacts=('core','transaction','navigation','ui'),
        scope_review='User-approved 75 percent conventional speed ceiling: native manual, load-dependent pursuit and one changed C03 cold voyage, unchanged quantum duration, retest refusal/retry/reopen. MAIN469 storage/core/lifecycle reused by exact overlay source hashes apart from reviewed kit presentation. No new persisted speed or quantum rules; no production/GPU claim.'))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerShipProfile.h"\n#include "WayfarerColdChain.h"\n#include "WayfarerFleet.h"\n#include "WayfarerInterface225.h"\n#include "WayfarerPumpStock.h"\n#include "WayfarerFreightPursuit.h"\n#include "WayfarerSmoothFlight.h"')
    head=head.replace('{"task","MAIN268"}','{"task","MAIN470"}').replace('processing268-native.json','cold470-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_FIXTURE"))')
    body=(HERE/'limits.inl').read_text('utf8')
    prior=E/'native/20261111-212434-875754'
    if '--followup' in sys.argv:
        old=read(prior/'native.json')
        failed={x['name'] for x in old['checks'] if not x['passed']}
        assert failed=={f'formal pursuit load {n} uses 75 percent speed ceiling' for n in (0,1)}
        assert read(prior/'overlay.json')==read(CAND/'overlay.json') and read(prior/'host-restored.json')['passed']
        write(out/'reuse.json',dict(original=str(prior/'native.json'),sha256=sha(prior/'native.json'),originalPassed=False,
            reusedChecks=[x['name'] for x in old['checks'] if x['passed']],
            reason='Only the pursuit probe illegally disabled required Incoming.Enabled and stopped before loaded acceleration could reach its ceiling. Runtime overlay unchanged.'))
        a=body.index('    if(!Check(TEXT("persisted unresolved C03 fault')
        b=body.index('    auto Plan=WFTransit::Plan',a)
        body=body[:a]+'    if(!Limited.Seed(Settled))return 2;\n'+body[b:]
        a=body.index('    FRun Healthy(');b=body.index('    const auto Bindings=',a)
        body=body[:a]+'''    FRun Repaired(Root/TEXT("save_limits"));
    const auto PriorRepaired=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_REPAIRED"))));
    if(!Repaired.Seed(PriorRepaired))return 2;
    Export(TEXT("repaired.json"),Repaired.D());
    Export(TEXT("pursuit.json"),Make({{"passed",Passed},{"samples",Pursuit}}));
    if(!Passed)return Finish();
'''+body[b:]
    code=(head+body+'\n}\n').encode();(out/'harness.cpp').write_bytes(code)
    seed=L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    old=read(L/'Automation/Evidence/Cold466/native-current.json');cold=Path(old['folder'])/'specialist-configured.json'
    baseline=Path(old['folder'])/'comparison.json'
    bindings=L/'Content/Vessels/C03/bindings.json'
    assert old['passed'] and read(seed)['flight']['dock']=='haven'
    write(out/'inputs.json',dict(seeds={str(p):sha(p) for p in (seed,cold,baseline,bindings,L/'Config/DefaultGame.ini')},harnessSHA256=sha(out/'harness.cpp'),ordinaryR2SHA256=read(L/'Automation/Evidence/Vessel464/normal-r2/plan.json')['normalExecutableSHA']))
    report=host/'Automation/Evidence/cold470-native.json';assert not report.exists()
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF470_OUT=str(out),WF470_BINDINGS=str(bindings),WF470_SNOW=str(seed),WF470_COLD=str(cold),WF470_BASELINE=str(baseline),
        WF470_FIXTURE=str(host/'Automation/Verification'/('save_cold470_'+uuid.uuid4().hex)),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    env['WF470_SETTLED']=str(Path(read(L/'Automation/Evidence/Cold468/native-current.json')['folder'])/'C03-standby-settled.json')
    env['WF470_REPAIRED']=str(prior/'repaired.json')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (L/src).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/src/p.relative_to(L/src)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        for row in read(CAND/'overlay.json')['files']:
            assert sha(L/src/row['path'])==row['productionSHA256'],'Production changed: reread candidate diff'
            p=CAND/'candidate'/row['path'];assert sha(p)==row['candidateSHA256']
            q=host/src/row['path'];changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        write(out/'overlay.json',read(CAND/'overlay.json'))
        changes[harness]=code
        before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,backup/p.name)
        makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        try:
            for p,data in changes.items():
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'thermal',out)
            assert report.is_file(),'Native report missing'
            shutil.copy2(report,out/'native.json');report.unlink();receipt=read(out/'native.json')
            assert result==0 and receipt['passed'],[x['name'] for x in receipt['checks'] if not x['passed']]
            env['WF470_PHASE']='reopen'
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'reopen',out)
            assert report.is_file()
            shutil.copy2(report,out/'reopen.json');report.unlink()
            assert result==0 and read(out/'reopen.json')['passed']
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
            write(out/'host-restored.json',dict(passed=all((p.exists() and p.read_bytes()==data) if data is not None else not p.exists() for p,data in before.items()),binaries={str(p):sha(p) for p in binaries}))
    assert hashes==sources()
    write(E/'native-current.json',dict(passed=True,folder=str(out),hostRestored=True,productionSourceUnchanged=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Native voyage recorded; production source and host restored.',flush=True)

if __name__=='__main__':main()
