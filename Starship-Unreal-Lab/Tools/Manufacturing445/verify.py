"""Compile isolated manufacturing overlay, exercise real saves, restore the shared host."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Manufacturing445'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279'),str(HERE)]
import native as runner
from overlay import build as overlay
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    hashes=sources();write(out/'production-source-hashes.json',hashes)
    candidate=overlay();write(out/'overlay.json',read(HERE/'candidate/manifest.json'))
    paths=[p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()]
    write(E/'test-plan.json',create(paths,task='MAIN445',test_only=True,impacts=('core','transaction'),scope_review='Isolated schema18 module commissioning: real unload, two navigation arrivals, transactional fit, legacy/free profile reuse, ledger replay, archive/concurrent writer, second process restore and shared core comparison. UI/Shipping and production integration remain pending. No GPU/personal saves.'))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    headers=['WayfarerManufacturing.h','WayfarerShipProfile.h','WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h']
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n'+''.join('#include "'+h+'"\n' for h in headers))
    head=head.replace('{"task","MAIN268"}','{"task","MAIN445"}').replace('processing268-native.json','manufacturing445-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF445_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;')
    head=head.replace('if(J==400){','if(false){')
    code=(head+(HERE/'native.inl').read_text('utf8')+'\n}\n').encode('utf8');(out/'harness.cpp').write_bytes(code)
    prior=read(LAB/'Automation/Evidence/Specialization437/native-current.json');seed=Path(prior['journeyFolder'])/'before-fit.json'
    assert prior['passed'] and read(seed)['flight']['dock']=='haven'
    write(out/'seed-provenance.json',dict(path=str(seed),sha256=sha(seed),personalSave=False,source='MAIN437 accepted synthetic campaign'))
    report=host/'Automation/Evidence/manufacturing445-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_manufacturing445_'+uuid.uuid4().hex)
    resume=Path(sys.argv[sys.argv.index('--reuse')+1]).resolve() if '--reuse' in sys.argv else None
    if resume:
        assert resume.is_relative_to((E/'native').resolve())
        assert read(resume/'host-restored.json')['passed'] and read(resume/'production-source-hashes.json')==hashes
        assert read(resume/'overlay.json')==read(out/'overlay.json'),'Gameplay changed; cannot reuse earlier journey'
        previous=read(resume/'journey.json')
        assert [c['name'] for c in previous['checks'] if not c['passed']]==['first explicit commit archives exact old bytes and uses envelope27','existing ore processing queue blocks module manufacturing in the opposite direction']
        root=Path(previous['fixtures']);assert root.resolve().is_relative_to((host/'Automation/Verification').resolve()) and root.name.startswith('save_')
        shutil.copy2(resume/'installed.json',out/'installed.json')
        write(out/'reused-journey.json',dict(path=str(resume/'journey.json'),sha256=sha(resume/'journey.json'),reusePassedChecks=32,correctedChecks=2,gameplayOverlayUnchanged=True))
    finish_from=Path(sys.argv[sys.argv.index('--finish-from')+1]).resolve() if '--finish-from' in sys.argv else None
    if finish_from:
        assert resume and finish_from.is_relative_to((E/'native').resolve())
        assert read(finish_from/'host-restored.json')['passed'] and read(finish_from/'production-source-hashes.json')==hashes
        assert read(finish_from/'overlay.json')==read(out/'overlay.json') and (finish_from/'harness.cpp').read_bytes()==code
        assert read(finish_from/'followup.json')['passed'] and read(finish_from/'reopen.json')['passed']
        write(out/'reused-followup.json',dict(folder=str(finish_from),followupSHA256=sha(finish_from/'followup.json'),reopenSHA256=sha(finish_from/'reopen.json')))
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF445_FIXTURE=str(root),WF445_OUT=str(out),WF445_SEED=str(seed),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/src).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/src/p.relative_to(LAB/src)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        changes.update({host/src/name:data for name,data in candidate.items()});changes[harness]=code
        for name in candidate:
            p=HERE/'candidate'/name;times[host/src/name]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        if finish_from:
            p=finish_from/'harness.cpp';times[harness]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        for n in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):changes[host/n]=(LAB/n).read_bytes()
        before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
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
            if runner.hidden(build,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            for phase in (('core',) if finish_from else ('followup','reopen','core') if resume else ('journey','reopen','core')):
                env['WF445_PHASE']=phase;env['WF445_FIXTURE']=str(root)+('_core' if phase=='core' else '')
                result=runner.hidden(run,host,env,phase,out)
                assert report.is_file(),'Native report missing'
                destination=out/('core-run.json' if phase=='core' else phase+'.json')
                shutil.copy2(report,destination);report.unlink();r=read(destination)
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
            baseline=read(LAB/'Automation/Evidence/Quantum439/native-current.json');old=read(Path(baseline['folder'])/'core.json');now=read(out/'core.json')
            def failures(x):return [r['name'] for r in x.get('checks',[]) if not r.get('pass',r.get('passed',False))]
            comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(old[k])) for k,v in now.items()}
            write(out/'core-comparison.json',comparison)
            assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New shared core failure'
            save_report=host/'Automation/Evidence/save-core-verification.json';old_save=save_report.read_bytes() if save_report.exists() else None
            try:
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerSaveAudit',*runner.FLAGS],host,env,'save-core',out)
                assert save_report.is_file();shutil.copy2(save_report,out/'save-core.json')
                assert result==0 and read(out/'save-core.json')['passed'],'Save-core regression failed'
            finally:
                if old_save is None:save_report.unlink(missing_ok=True)
                else:save_report.write_bytes(old_save)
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
    write(E/'native-current.json',dict(passed=True,folder=str(out),journeyFolder=str(resume or out),correctedFolder=str(finish_from or out),productionSourceHashes=hashes,overlay=read(HERE/'candidate/manifest.json'),hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Isolated module manufacturing and native recovery verified; production/host unchanged.',flush=True)

if __name__=='__main__':main()
