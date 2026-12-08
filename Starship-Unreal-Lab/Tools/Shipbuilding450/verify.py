"""Normal-token, hidden NullRHI baseline + isolated shipbuilding + durable reopen."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Shipbuilding450'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279'),str(HERE)]
import native as runner
from prepare import build
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    assert read(LAB/'Automation/Evidence/Manufacturing448/normal-r2/acceptance-verified.json')['passed']
    overlay=build();hashes=sources()
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes);write(out/'candidate.json',read(E/'candidate.json'))
    write(E/'running.json',dict(folder=str(out),pid=os.getpid(),state='preparing',personalSaveAccessed=False))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    headers=['WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h']
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n'+''.join('#include "'+h+'"\n' for h in headers))
    head=head.replace('{"task","MAIN268"}','{"task","MAIN450"}').replace('processing268-native.json','shipbuilding450-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF450_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;')
    head=head.replace('if(J==400){','if(false){')
    core=(HERE/'native.inl').read_text('utf8').split('    auto Status=',1)[0]+'    return Finish();\n}\n'
    basecode=(head+core).encode()
    candidatecode=(head.replace('G->StellarEnabled=true;','G->Session.ShipbuildingCandidate=true;G->StellarEnabled=true;').replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerShipbuilding.h"\n#include "WayfarerVessel.h"')+(HERE/'native.inl').read_text('utf8')+'\n}\n').encode()
    (out/'baseline-harness.cpp').write_bytes(basecode);(out/'harness.cpp').write_bytes(candidatecode)
    seed=Path(read(LAB/'Automation/Evidence/Specialization437/native-current.json')['journeyFolder'])/'before-fit.json'
    assert read(seed)['flight']['dock']=='haven'
    write(out/'seed-reference.json',dict(path=str(seed),sha256=sha(seed),personalSave=False))
    report=host/'Automation/Evidence/shipbuilding450-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_shipbuilding450_'+uuid.uuid4().hex)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF450_FIXTURE=str(root),WF450_OUT=str(out),WF450_SEED=str(seed),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3']
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    reuse=Path(sys.argv[sys.argv.index('--reuse-baseline')+1]).resolve() if '--reuse-baseline' in sys.argv else None
    if reuse:
        assert reuse.is_relative_to((E/'native').resolve()) and read(reuse/'host-restored.json')['passed']
        assert read(reuse/'production-source-hashes.json')==hashes and (reuse/'baseline-harness.cpp').read_bytes()==basecode
        assert read(reuse/'baseline/save-core.json')['passed'] and read(reuse/'baseline/core-run.json')['passed']
        shutil.copytree(reuse/'baseline',out/'baseline')
        write(out/'baseline-reuse.json',dict(path=str(reuse/'baseline'),coreSHA=sha(reuse/'baseline/core.json'),saveSHA=sha(reuse/'baseline/save-core.json')))
    journey_reuse=Path(sys.argv[sys.argv.index('--reuse-journey')+1]).resolve() if '--reuse-journey' in sys.argv else None
    if journey_reuse:
        assert journey_reuse.is_relative_to((E/'native').resolve()) and read(journey_reuse/'host-restored.json')['passed']
        assert read(journey_reuse/'production-source-hashes.json')==hashes and read(journey_reuse/'candidate.json')==read(out/'candidate.json')
        oldcode=(journey_reuse/'harness.cpp').read_bytes()
        assert oldcode.replace(b'Quote(TEXT("parts"),1,',b'Quote(TEXT("water"),1,')==candidatecode,'Only corrected post-reopen stock probe may differ'
        priorjourney=read(journey_reuse/'journey.json');assert priorjourney['passed']
        priorreopen=read(journey_reuse/'reopen.json')
        assert [x['name'] for x in priorreopen['checks'] if not x['passed']]==['schema19 campaign still supports actual trade unload and reload']
        assert priorreopen['finalState']==read(journey_reuse/'owned.json'),'Failed probe must have made no change'
        root=Path(priorjourney['fixtures']);assert root.resolve().is_relative_to((host/'Automation/Verification').resolve()) and root.name.startswith('save_shipbuilding450_')
        reused=[]
        for name in ('journey','owned','collect-quote','first-batch','batches','supplied','started','voyages','ready','accounting'):
            p=journey_reuse/(name+'.json');shutil.copy2(p,out/p.name);reused.append(dict(path=str(p),sha256=sha(p)))
        write(out/'journey-reuse.json',dict(sources=reused,reason='Only failed post-reopen trade stock probe corrected; gameplay and completed journey unchanged'))
    def core_run(label):
        p=out/label;p.mkdir(exist_ok=True);env.update(WF450_PHASE='core',WF450_OUT=str(p),WF450_FIXTURE=str(root)+'_'+label)
        result=runner.hidden(run,host,env,'core',p)
        assert report.is_file();shutil.copy2(report,p/'core-run.json');report.unlink()
        assert result==0 and read(p/'core-run.json')['passed']
        save_report=host/'Automation/Evidence/save-core-verification.json';prior=save_report.read_bytes() if save_report.exists() else None
        try:
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerSaveAudit',*runner.FLAGS],host,env,'save-core',p)
            assert save_report.is_file();shutil.copy2(save_report,p/'save-core.json')
            assert result==0 and read(p/'save-core.json')['passed'],'save core failed'
        finally:
            if prior is None:save_report.unlink(missing_ok=True)
            else:save_report.write_bytes(prior)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/src).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/src/p.relative_to(LAB/src)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        for n in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):changes[host/n]=(LAB/n).read_bytes()
        candidates={host/src/name:body for name,body in overlay.items()}
        allpaths=set(changes)|set(candidates)|{harness}
        before={p:p.read_bytes() if p.exists() else None for p in allpaths};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in allpaths if p.exists()}
        journal=[]
        for number,(p,data) in enumerate(before.items()):
            name=f'source-before/{number:04d}.bin' if data is not None else None
            if name:b=out/name;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(data)
            journal.append(dict(path=str(p),backup=name,sha256=sha(out/name) if name else None,timestamps=stamps.get(p)))
        write(out/'restore-journal.json',dict(host=str(host),source=journal))
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,backup/p.name)
        makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():
                assert makefile.resolve().is_relative_to(host.resolve()) and not makefile.is_symlink()
                shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if not reuse:
                harness.write_bytes(basecode)
                if runner.hidden(command+['-log='+str(out/'baseline-ubt.log')],host,env,'baseline-compile',out):raise RuntimeError('Baseline build failed')
                core_run('baseline');print('Current production baseline recorded.',flush=True)
            for p,data in candidates.items():
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                source=HERE/'candidate'/p.relative_to(host/src)
                os.utime(p,ns=(source.stat().st_atime_ns,source.stat().st_mtime_ns))
            harness.write_bytes(candidatecode)
            if runner.hidden(command+['-log='+str(out/'candidate-ubt.log')],host,env,'candidate-compile',out):raise RuntimeError('Candidate build failed')
            for phase in (('reopen',) if journey_reuse else ('journey','reopen')):
                env.update(WF450_PHASE=phase,WF450_OUT=str(out),WF450_FIXTURE=str(root))
                result=runner.hidden(run,host,env,phase,out)
                assert report.is_file();shutil.copy2(report,out/(phase+'.json'));report.unlink()
                r=read(out/(phase+'.json'));assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
                print(phase+' passed',flush=True)
            core_run('candidate-core')
            def failures(x):return [r['name'] for r in x.get('checks',[]) if not r.get('pass',r.get('passed',False))]
            old=read(out/'baseline/core.json');now=read(out/'candidate-core/core.json')
            comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(old[k])) for k,v in now.items()}
            write(out/'core-comparison.json',comparison)
            assert set(old)==set(now) and all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New shared core failure'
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
            write(out/'host-restored.json',dict(passed=True,binaries={str(p):sha(p) for p in binaries},changedPaths=len(before)))
    assert sources()==hashes
    write(E/'native-current.json',dict(task='MAIN450',passed=True,folder=str(out),productionSourceHashes=hashes,candidate=read(E/'candidate.json'),hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,coreComparedTo='Current unmodified MAIN448, native baseline failures disclosed in core-comparison.json'))
    write(E/'running.json',dict(folder=str(out),pid=None,state='complete'))
    print('Construction supply/start/ownership, durable reopen and baseline comparison complete.',flush=True)
if __name__=='__main__':main()
