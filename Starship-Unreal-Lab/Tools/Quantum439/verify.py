"""MAIN439 rapid quantum navigation, independent persistence and old route compatibility, no GPU."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Quantum439'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
import native as runner
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create
from Session370.capture import read,write,sha,sources

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);source=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/source/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    before_sources=sources();write(out/'source-hashes.json',before_sources)
    baseline=read(E/'before.json');paths=[(source/n).as_posix() for n in baseline]
    paths += [(source/'Public/WayfarerQuantumNavigation.h').as_posix(),(source/'Private/WayfarerQuantumNavigation.cpp').as_posix(),'Tools/Quantum439/native.inl','Tools/Quantum439/verify.py']
    write(E/'test-plan.json',create(paths,task='MAIN439',test_only=True,impacts=('navigation','core'),scope_review='Versioned rapid route, material-phase collision, handoff and event presentation. No production configuration enable or personal saves.'))
    template_code=template.read_text('utf-8-sig');head,processing=template_code.split('    Check(TEXT("new and static legacy',1)
    headers=['WayfarerQuantumNavigation.h','WayfarerSmoothFlight.h','WayfarerFlightPath.h','WayfarerPlanetSurface.h','WayfarerRoutePreview.h','WayfarerStellarTransitAudit.h','WayfarerFreightPursuit.h','WayfarerFreightSecurity.h','WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h']
    code=''.join('#include "'+h+'"\n' for h in headers)+head
    code=code.replace('{"task","MAIN268"}','{"task","MAIN439"}').replace('processing268-native.json','quantum439-native.json')
    code=code.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_FIXTURE"))')
    code=code.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;')
    code=code.replace('G->TickNavigation(.02f,true);if(J==400)','G->TickNavigation(.02f,true);if(WFSecurity::Phase(D())==TEXT("decision")){G->CheckpointNavigation();G->Session.ChooseEscape();}if(WFSecurity::Phase(D())==TEXT("await")){Remote();if(!G->Travel())return false;G->External=false;}if(J==400)')
    code+='''if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_PHASE"))==TEXT("core")){
        auto Core=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}});
        FFileHelper::SaveStringToFile(Json(Core),*(FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_OUT"))/TEXT("core.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Finish();}
    '''
    code+=(HERE/'native.inl').read_text('utf8')+'\n}\n'
    (out/'harness.cpp').write_bytes(code.encode('utf8'))
    prior=read(LAB/'Automation/Evidence/Outer425/native-current.json');seed=Path(read(LAB/'Automation/Evidence/Specialization437/native-current.json')['journeyFolder'])/'before-fit.json'
    assert read(seed)['flight']['dock']=='haven'
    write(out/'seed-provenance.json',dict(path=str(seed),sha256=sha(seed),personalSave=False))
    report=host/'Automation/Evidence/quantum439-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_quantum439_'+uuid.uuid4().hex)
    legacy=read(E/'legacy-baseline.json');legacy_report=Path(legacy['folder'])/'stellar-transit-verification.json'
    assert legacy['passed'] and sha(legacy_report)==legacy['baselineReportSHA256']
    write(out/'baseline-provenance.json',dict(path=str(legacy_report),sha256=sha(legacy_report),module=legacy['baselineModuleSHA256']))
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF439_FIXTURE=str(root),WF439_OUT=str(out),WF439_SEED=str(seed),WF439_LEGACY_BASELINE=str(legacy_report),DOTNET_CLI_TELEMETRY_OPTOUT='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    resume=Path(sys.argv[sys.argv.index('--resume')+1]).resolve() if '--resume' in sys.argv else None
    if resume:
        assert resume.is_relative_to((E/'native').resolve()) and read(resume/'source-hashes.json')==before_sources
        assert read(resume/'journey.json')['passed'] and read(resume/'reopen.json')['passed'] and read(resume/'host-restored.json')['passed']
        write(out/'reused-journey.json',dict(folder=str(resume),journeySHA256=sha(resume/'journey.json'),reopenSHA256=sha(resume/'reopen.json')))
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/source).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/source/p.relative_to(LAB/source)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        changes[harness]=code.encode('utf8')
        for n in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):changes[host/n]=(LAB/n).read_bytes()
        before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()];assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,backup/p.name)
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
            if makefile.is_file():
                assert makefile.resolve().is_relative_to(host.resolve()) and not makefile.is_symlink()
                shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(build,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            phases=('core',) if resume else ('journey','reopen','core')
            for phase in phases:
                env['WF439_PHASE']=phase
                if phase=='core':env['WF439_FIXTURE']=str(root)+'_core'
                result=runner.hidden(run,host,env,phase,out)
                assert report.is_file(),'Native report missing'
                destination=out/('core-run.json' if phase=='core' else phase+'.json')
                shutil.copy2(report,destination);report.unlink();r=read(destination)
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
            if 'core' in phases:
                old=read(Path(prior['folder'])/'core.json');now=read(out/'core.json')
                def failures(x):return [r['name'] for r in x.get('checks',[]) if not r.get('pass',r.get('passed',False))]
                comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(old[k])) for k,v in now.items()}
                write(out/'core-comparison.json',comparison)
                assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New shared-core failure'
            save_report=host/'Automation/Evidence/save-core-verification.json'
            old_save=save_report.read_bytes() if save_report.exists() else None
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
    assert sources()==before_sources
    write(E/'native-current.json',dict(passed=True,folder=str(out),journeyFolder=str(resume or out),sources=before_sources,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Rapid quantum chain, independent reopen and old route/core comparison completed.',flush=True)
if __name__=='__main__':main()
