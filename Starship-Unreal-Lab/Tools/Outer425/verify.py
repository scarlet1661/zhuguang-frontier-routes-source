"""MAIN425 finite pursuit proof, real Unreal CPU code, isolated synthetic state only."""
import ctypes, datetime, hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;TOOLS=LAB/'Tools'
sys.path.insert(0,str(TOOLS/'World279'));sys.path.insert(0,str(TOOLS))
import native as runner
from Workflow.resource_budget import reserve, check_ubt_trace_access
from Session370.capture import sha, read, write, sources

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host)
    source=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=TOOLS/'Processing268/WayfarerProcessing268AuditCommandlet.cpp'
    harness=host/source/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=LAB/'Automation/Evidence/Outer425/native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True);before_sources=sources();write(out/'source-hashes.json',before_sources)
    code=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy')[0]
    code='#include "WayfarerStellar.h"\n#include "WayfarerContractProgression.h"\n#include "WayfarerFreightPursuit.h"\n#include "WayfarerSmoothFlight.h"\n#include "WayfarerFreightSecurity.h"\n#include "WayfarerReliabilityAudit.h"\n#include "WayfarerTransportAudit.h"\n#include "WayfarerFarmTradeAudit.h"\n#include "WayfarerMineTradeAudit.h"\n#include "WayfarerRepairAudit.h"\n#include "WayfarerEngineerAudit.h"\n'+code
    code=code.replace('auto Finish=[&]','bool CheckStepA=true,CheckStepB=true;auto Stats=Make();auto Finish=[&]')
    code=code.replace('{"task","MAIN268"}','{"task","MAIN425"},{"metrics",Stats}')
    code=code.replace('processing268-native.json','outer425-native.json')
    fixtures=host/'Automation/Verification'/('save_outer425_'+uuid.uuid4().hex)
    code=code.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)',
                      'FPlatformMisc::GetEnvironmentVariable(TEXT("WF425_FIXTURE"))')
    journey=(HERE/'native.inl').read_text('utf-8')
    core='''auto Core403=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}});
    FFileHelper::SaveStringToFile(Json(Core403),*(Out/TEXT("core.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);'''
    code=code.replace('G->StellarEnabled=true;', 'G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;')
    code=code.replace('G->TickNavigation(.02f,true);if(J==400)', 'G->TickNavigation(.02f,true);if(WFSecurity::Phase(D())==TEXT("decision")){G->CheckpointNavigation();G->Session.ChooseEscape();}if(WFSecurity::Phase(D())==TEXT("await")){Remote();if(!G->Travel())return false;G->External=false;}if(J==400)')
    finish='--finish' in sys.argv
    compat='--compat' in sys.argv
    if finish:
        code+='auto Farm=WFFarmTradeAudit::Run();Check(TEXT("focused farm trade compatibility"),B(Farm,"passed"));auto Core=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF425_CORE_BASE"))));Set(Core,"farm",Farm);FFileHelper::SaveStringToFile(Json(Core),*(FPlatformMisc::GetEnvironmentVariable(TEXT("WF425_OUT"))/TEXT("core.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Finish();\n}\n'
    else:code+=journey.replace('// CORE425',core)+'\n}\n' 
    report=host/'Automation/Evidence/outer425-native.json';assert not report.exists()
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF425_CORE_BASE=str(LAB/'Automation/Evidence/Outer425/native/20261110-125600-036252/core.json'),WF425_OUT=str(out),WF425_FIXTURE=str(fixtures),DOTNET_CLI_TELEMETRY_OPTOUT='1')
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    print(out,flush=True)
    b=out/'host-rollback';b.mkdir()
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/source).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/source/p.relative_to(LAB/source)
            if not q.is_file() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        changes[harness]=code.encode('utf-8')
        for name in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):
            changes[host/name]=(LAB/name).read_bytes()
        before={p:p.read_bytes() if p.exists() else None for p in changes}
        old_times={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,Path(b)/p.name)
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if runner.hidden(build,host,env,'compile',out):raise RuntimeError('Build failed; see '+str(out/'ubt.log'))
            for phase in (('finish',) if finish else ('journey','reopen')):
                env['WF425_PHASE']=phase
                code0=runner.hidden(run,host,env,phase,out)
                assert report.is_file(),'Missing native report'
                shutil.copy2(report,out/(phase+'.json'));report.unlink()
                r=read(out/(phase+'.json'))
                assert code0==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
            if not compat:
                baseline=read(LAB/'Automation/Evidence/Defense405/native-current.json')
                before_core=read(Path(baseline['folder'])/'core.json');now=read(out/'core.json')
                def failures(r):return [x['name'] for x in r['checks'] if not x.get('pass',x.get('passed',False))]
                assert all(r['passed'] or failures(r)==failures(before_core[k]) for k,r in now.items()),'New shared-core failure'
                save_report=host/'Automation/Evidence/save-core-verification.json'
                prior=save_report.read_bytes() if save_report.exists() else None
                try:
                    code0=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerSaveAudit',*runner.FLAGS],host,env,'save-core',out)
                    assert save_report.is_file();shutil.copy2(save_report,out/'save-core.json')
                    assert code0==0 and read(save_report)['passed'],'Storage compatibility failed'
                finally:
                    if prior is None:save_report.unlink(missing_ok=True)
                    else:save_report.write_bytes(prior)
        finally:
            for p,data in before.items():
                if data is None:p.unlink(missing_ok=True)
                else:p.write_bytes(data);os.utime(p,ns=old_times[p])
            # Crash shutdown can briefly retain the mapped DLL after the launcher
            # exits. Retain backups on any failure; never delete the only rollback.
            for p in binaries:
                for attempt in range(20):
                    try:shutil.copy2(b/p.name,p);break
                    except OSError:
                        if attempt==19:raise
                        time.sleep(.5)
                assert sha(p)==sha(b/p.name)
            write(out/'host-restored.json',dict(passed=True,files={str(p):sha(p) for p in binaries}))
    assert sources()==before_sources
    write(LAB/('Automation/Evidence/Outer425/compat-current.json' if compat else 'Automation/Evidence/Outer425/native-current.json'),dict(folder=str(out),fullProof=str(LAB/'Automation/Evidence/Outer425/native/20261110-125600-036252'),focusedFinish=finish,sources=before_sources,passed=True,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Native contract progression and cross-process recovery passed.',flush=True)
if __name__=='__main__':main()
