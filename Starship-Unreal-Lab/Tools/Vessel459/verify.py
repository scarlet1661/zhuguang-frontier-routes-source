"""Hidden NullRHI state transaction + cross-process + changed save core."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel459'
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
    build();hashes=sources();out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    prior_compile=next((p for p in sorted((E/'native').iterdir(),reverse=True) if p!=out and (p/'compile-safety.json').is_file() and read(p/'compile-safety.json')['exitCode']==0 and read(p/'production-source-hashes.json')==hashes),None)
    write(out/'production-source-hashes.json',hashes);write(out/'candidate.json',read(E/'candidate.json'))
    baseline=Path(read(LAB/'Automation/Evidence/Shipbuilding450/native-current.json')['folder'])
    assert read(baseline/'host-restored.json')['passed'] and read(baseline/'production-source-hashes.json')==hashes
    seed=baseline/'owned.json';assert read(seed)['flight']['dock']=='haven'
    write(out/'seed-reference.json',dict(path=str(seed),sha256=sha(seed),personalSave=False))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    headers=['WayfarerFleet.h','WayfarerVessel.h','WayfarerColdChain.h','WayfarerPumpStock.h','WayfarerDriveDamage.h','WayfarerReliabilityAudit.h','WayfarerTransportAudit.h','WayfarerFarmTradeAudit.h','WayfarerMineTradeAudit.h','WayfarerRepairAudit.h','WayfarerEngineerAudit.h']
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n'+''.join('#include "'+h+'"\n' for h in headers))
    head=head.replace('{"task","MAIN268"}','{"task","MAIN459"}').replace('processing268-native.json','vessel459-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF459_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;G->Session.ShipbuildingCandidate=true;G->Session.VesselCandidate=true;')
    head=head.replace('if(J==400){','if(false){')
    code=(head+(HERE/'native.inl').read_text('utf8')+'\n}\n').encode();(out/'harness.cpp').write_bytes(code)
    report=host/'Automation/Evidence/vessel459-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_vessel459_'+uuid.uuid4().hex)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF459_FIXTURE=str(root),WF459_OUT=str(out),WF459_SEED=str(seed),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-ForceHeaderGeneration','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    changes={};times={}
    for p in (LAB/src).rglob('*'):
        if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
        q=host/src/p.relative_to(LAB/src)
        if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    # Previous geometry overlays restore source bytes/timestamps, but their .obj
    # files still describe the overlay. Invalidate exactly that known source set.
    for prior in ('Vessel456','Vessel458'):
        for p in (LAB/'Tools'/prior/'candidate').rglob('*'):
            if not p.is_file():continue
            rel=p.relative_to(LAB/'Tools'/prior/'candidate');original=LAB/src/rel
            if original.is_file():
                q=host/src/rel;changes[q]=original.read_bytes()
                if prior_compile:times[q]=(original.stat().st_atime_ns,original.stat().st_mtime_ns)
    for folder in (LAB/'Tools/Shipbuilding450/candidate',HERE/'candidate'):
        for p in folder.rglob('*'):
            if p.is_file():q=host/src/p.relative_to(folder);changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for n in ('SourceData/domain-unity-oracle.json','Automation/Fixtures/catalog-legacy-v1.json'):changes[host/n]=(LAB/n).read_bytes()
    changes[harness]=code
    write(out/'input-hashes.json',dict(candidate={p.relative_to(HERE).as_posix():sha(p) for p in (HERE/'candidate').rglob('*') if p.is_file()},baseCandidate={str(p):sha(p) for p in (LAB/'Tools/Shipbuilding450/candidate').rglob('*') if p.is_file()},harness=sha(out/'harness.cpp')))
    before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
    journal=[]
    for n,(p,data) in enumerate(before.items()):
        name=f'source-before/{n:04d}.bin' if data is not None else None
        if name:b=out/name;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(data)
        journal.append(dict(path=str(p),backup=name,sha256=sha(out/name) if name else None,timestamps=stamps.get(p)))
    write(out/'restore-journal.json',dict(host=str(host),source=journal))
    binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()];assert len(binaries)>=3
    for p in binaries:shutil.copy2(p,backup/p.name)
    makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
    with reserve('build',timeout=60,three_action_compile=True):
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                # Fresh timestamp matches these bytes; do not reuse a newer
                # object compiled from a different restored overlay.
                if prior_compile and p in times:os.utime(p,ns=times[p])
            if prior_compile:write(out/'compile-baseline-reuse.json',dict(path=str(prior_compile),reason='This runner last compiled these restored production sources successfully; unchanged candidate timestamps retained. Changed sources and harness compile normally.'))
            if makefile.is_file():shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            for phase in ('journey','reopen','core'):
                folder=out/phase if phase=='core' else out;folder.mkdir(exist_ok=True)
                env.update(WF459_PHASE=phase,WF459_OUT=str(folder),WF459_FIXTURE=str(root)+('_core' if phase=='core' else ''))
                result=runner.hidden(run,host,env,phase,folder)
                assert report.is_file();shutil.copy2(report,out/(phase+'-run.json'));report.unlink()
                receipt=read(out/(phase+'-run.json'))
                assert result==0 and receipt['passed'],[x for x in receipt['checks'] if not x['passed']]
                print(phase+' passed',flush=True)
            old=read(baseline/'candidate-core/core.json');now=read(out/'core/core.json')
            def failures(d):return [r['name'] for r in d.get('checks',[]) if not r.get('pass',r.get('passed',False))]
            comparison={k:dict(passed=v.get('passed',False),failures=failures(v),baselineFailures=failures(old[k])) for k,v in now.items()}
            write(out/'core-comparison.json',comparison)
            assert set(old)==set(now) and all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values()),'New core failure'
            save_report=host/'Automation/Evidence/save-core-verification.json';prior=save_report.read_bytes() if save_report.exists() else None
            try:
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerSaveAudit',*runner.FLAGS],host,env,'save-core',out)
                assert save_report.is_file();shutil.copy2(save_report,out/'save-core.json')
                assert result==0 and read(out/'save-core.json')['passed'],'Save core failed'
            finally:
                if prior is None:save_report.unlink(missing_ok=True)
                else:save_report.write_bytes(prior)
            write(E/'native-current.json',dict(task='MAIN459',passed=True,folder=str(out),inputs=read(out/'input-hashes.json'),productionSourceHashes=hashes,installed=False,gpuVerified=False,actorSwapTested=False))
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
if __name__=='__main__':main()
