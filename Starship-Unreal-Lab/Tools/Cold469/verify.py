"""Isolated cooling-fault lifetime and post-delivery repair; preserve current release."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;CAND=HERE;E=L/'Automation/Evidence/Cold469'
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
    save_only='--save-only' in sys.argv
    followup='--finish-only' in sys.argv or save_only
    body=HERE/('finish.inl' if followup else 'lifecycle.inl')
    prior=E/'native/20261111-205339-921089'
    if followup:
        receipt=read(prior/'native.json')
        assert len(receipt['checks'])==15 and all(x['passed'] for x in receipt['checks'][:14])
        assert read(prior/'overlay.json')==read(CAND/'overlay.json') and read(prior/'host-restored.json')['passed']
        write(out/'reuse.json',dict(source=str(prior/'native.json'),sha256=sha(prior/'native.json'),checks=[x['name'] for x in receipt['checks'][:14]],originalRunPassed=False,reason='Only synthetic berth fixture omitted scene_context; candidate runtime unchanged.',states={str(prior/n):sha(prior/n) for n in ('carried-available.json','repaired.json')}))
    if save_only:
        finished=E/'native/20261111-205707-296104'
        assert read(finished/'native.json')['passed'] and read(finished/'reopen.json')['passed'] and read(finished/'host-restored.json')['passed']
        assert read(finished/'overlay.json')==read(CAND/'overlay.json')
        assert all(x['passed'] or x['failures']==x['baselineFailures'] for x in read(finished/'core-comparison.json')['results'].values())
        write(out/'reuse-followup.json',{str(finished/n):sha(finished/n) for n in ('native.json','reopen.json','core.json','core-comparison.json')})
    write(E/'test-plan.json',create(['Tools/Cold469/verify.py','Tools/Cold469/lifecycle.inl','Tools/Cold469/finish.inl',*[str((CAND/'candidate'/x['path']).relative_to(L)) for x in read(CAND/'overlay.json')['files']]],task='MAIN469',test_only=True,impacts=('core','transaction','ui'),
        scope_review='Only changed lifecycle: next orders/free departure/next contract, post-settlement repair, rejected commits and reopen, old installation identity, exact schema migration archive and existing vessel swap guard. Reuse MAIN468 full voyage. No balance changes, visuals or installation.'))
    shutil.copy2(E/'test-plan.json',out/'test-plan.json')
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerShipProfile.h"\n#include "WayfarerColdChain.h"\n#include "WayfarerFleet.h"\n#include "WayfarerInterface225.h"\n#include "WayfarerPumpStock.h"')
    for header in ('WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h'):
        head='#include "'+header+'"\n'+head
    head=head.replace('{"task","MAIN268"}','{"task","MAIN469"}').replace('processing268-native.json','cold469-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_FIXTURE"))')
    code=(head+body.read_text('utf8')+'\n}\n').encode();(out/'harness.cpp').write_bytes(code)
    seed=L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    old=read(L/'Automation/Evidence/Cold466/native-current.json');cold=Path(old['folder'])/'specialist-configured.json'
    baseline=Path(old['folder'])/'comparison.json'
    bindings=L/'Content/Vessels/C03/bindings.json'
    settled=Path(read(L/'Automation/Evidence/Cold468/native-current.json')['folder'])/'C03-standby-settled.json'
    assert old['passed'] and read(seed)['flight']['dock']=='haven'
    write(out/'inputs.json',dict(seeds={str(p):sha(p) for p in (seed,cold,baseline,bindings,settled,L/'Config/DefaultGame.ini')},harnessSHA256=sha(out/'harness.cpp'),ordinaryR2SHA256=read(L/'Automation/Evidence/Vessel464/normal-r2/plan.json')['normalExecutableSHA']))
    report=host/'Automation/Evidence/cold469-native.json';assert not report.exists()
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF469_OUT=str(out),WF469_SETTLED=str(settled),WF469_BINDINGS=str(bindings),WF469_SNOW=str(seed),WF469_COLD=str(cold),WF469_BASELINE=str(baseline),
        WF469_FIXTURE=str(host/'Automation/Verification'/('save_cold469_'+uuid.uuid4().hex)),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    env.update(WF469_PRIOR=str(prior),WF469_PHASE='finish')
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
        for n in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):
            changes[host/n]=(L/n).read_bytes()
        write(out/'storage-fixtures.json',{n:sha(L/n) for n in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json')})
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
            if not save_only:
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'thermal',out)
                assert report.is_file(),'Native report missing'
                shutil.copy2(report,out/'native.json');report.unlink();receipt=read(out/'native.json')
                assert result==0 and receipt['passed'],[x['name'] for x in receipt['checks'] if not x['passed']]
            if followup and not save_only:
                env['WF469_PHASE']='reopen'
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'reopen',out)
                assert report.is_file();shutil.copy2(report,out/'reopen.json');report.unlink()
                assert result==0 and read(out/'reopen.json')['passed']
                baseline_root=Path(read(L/'Automation/Evidence/Vessel459/native-current.json')['folder'])
                oldcore=read(baseline_root/'core/core.json');newcore=read(out/'core.json')
                def failures(d):return [r['name'] for r in d.get('checks',[]) if not r.get('pass',r.get('passed',False))]
                comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(oldcore[k])) for k,v in newcore.items()}
                write(out/'core-comparison.json',dict(baseline=str(baseline_root/'core/core.json'),baselineSHA256=sha(baseline_root/'core/core.json'),results=comparison))
                assert set(newcore)==set(oldcore) and all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New core failure'
            if followup:
                save_report=host/'Automation/Evidence/save-core-verification.json';save_before=save_report.read_bytes() if save_report.exists() else None
                try:
                    result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerSaveAudit',*runner.FLAGS],host,env,'save-core',out)
                    assert save_report.is_file();shutil.copy2(save_report,out/'save-core.json')
                    assert result==0 and read(out/'save-core.json')['passed'],'Save core failed'
                finally:
                    if save_before is None:save_report.unlink(missing_ok=True)
                    else:save_report.write_bytes(save_before)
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
