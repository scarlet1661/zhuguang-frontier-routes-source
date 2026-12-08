"""Close the specific MAIN437 business-path evidence gaps without touching the frozen release."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Specialization444'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279')]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    hashes=sources();write(out/'source-hashes.json',hashes)
    write(E/'test-plan.json',create(['Tools/Specialization444/verify.py','Tools/Specialization444/business.inl'],task='MAIN444',test_only=True,scope_review='Only missing industrial/freight-cold/cold-specialist comparative settlements. Reuse MAIN437 transaction/save and MAIN439 navigation regressions. Production source/config/candidate unchanged; no GPU or unrelated regression.'))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerShipProfile.h"\n#include "WayfarerColdChain.h"\n#include "WayfarerContractProgression.h"')
    head=head.replace('{"task","MAIN268"}','{"task","MAIN444"}').replace('processing268-native.json','business444-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF444_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;')
    # Do not repeat the old mid-flight save/reopen test. Each resulting ledger is reopened once.
    head=head.replace('if(J==400){','if(false){')
    code=(head+(HERE/'business.inl').read_text('utf8')+'\n}\n').encode('utf8');(out/'harness.cpp').write_bytes(code)
    old=read(LAB/'Automation/Evidence/Specialization437/native-current.json');seed=Path(old['journeyFolder'])/'cold-ready.json'
    assert old['passed'] and read(seed)['credits']==8900
    write(out/'seed-provenance.json',dict(path=str(seed),sha256=sha(seed),personalSave=False,source='accepted MAIN437 independent campaign'))
    report=host/'Automation/Evidence/business444-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_business444_'+uuid.uuid4().hex)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF444_FIXTURE=str(root),WF444_OUT=str(out),WF444_SEED=str(seed),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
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
        changes[harness]=code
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
            result=runner.hidden(run,host,env,'business',out)
            assert report.is_file(),'Native report missing'
            shutil.copy2(report,out/'business-native.json');report.unlink();r=read(out/'business-native.json')
            assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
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
    write(E/'native-current.json',dict(passed=True,folder=str(out),sourceHashes=hashes,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Missing three business outcomes recorded; frozen release and host restored.',flush=True)

if __name__=='__main__':main()
