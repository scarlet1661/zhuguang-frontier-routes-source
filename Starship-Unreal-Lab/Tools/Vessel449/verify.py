"""Compile candidate in existing ordinary NullRHI host. No production or personal saves."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel449'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279'),str(HERE)]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    assert read(LAB/'Automation/Evidence/Manufacturing448/normal-r2/acceptance-verified.json')['passed']
    hashes=sources();candidate=read(E/'candidate.json')
    for row in candidate['changes']:
        assert sha(HERE/'candidate'/row['path'])==row['sha256']
        if row['baseline']:assert sha(LAB/src/row['path'])==row['baseline']
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes);write(out/'candidate.json',candidate)
    # No scene/render/save-format changes. Existing K01 geometry and movement untouched.
    scope='CPU-only isolated ship-layout candidate, no production sources changed. Compare24 K01 packing states against exact previous source, reserved-cargo mixes, C03 boundaries/invalid maps, and one existing K01 buy/reload/unload. No new art or visual changes exist yet. Full native-map, flight and GPU reruns deferred until ship integration, not represented as passed.'
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN449',test_only=True,scope_review=scope))
    head=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy',1)[0]
    head=head.replace('#include "WayfarerProcessing.h"','#include "WayfarerProcessing.h"\n#include "WayfarerVessel.h"')
    head=head.replace('{"task","MAIN268"}','{"task","MAIN449"}').replace('processing268-native.json','vessel449-native.json')
    head=head.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)','FPlatformMisc::GetEnvironmentVariable(TEXT("WF449_FIXTURE"))')
    head=head.replace('G->StellarEnabled=true;','G->StellarEnabled=true;G->Session.SmoothFlightCandidate=true;G->Session.RapidQuantumCandidate=true;')
    code=(head+(HERE/'native.inl').read_text('utf8')+'\n}\n').encode()
    (out/'harness.cpp').write_bytes(code)
    seed=Path(read(LAB/'Automation/Evidence/Specialization437/native-current.json')['journeyFolder'])/'before-fit.json'
    assert read(seed)['flight']['dock']=='haven'
    write(out/'seed-reference.json',dict(path=str(seed),sha256=sha(seed),personalSave=False))
    report=host/'Automation/Evidence/vessel449-native.json';assert not report.exists()
    root=host/'Automation/Verification'/('save_vessel449_'+uuid.uuid4().hex)
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF449_FIXTURE=str(root),WF449_OUT=str(out),WF449_SEED=str(seed),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/src).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/src/p.relative_to(LAB/src)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        for row in candidate['changes']:
            p=HERE/'candidate'/row['path'];q=host/src/row['path'];data=p.read_bytes()
            if row['path']=='Public/WayfarerCargo.h':data=data.replace(b'    static TArray<FWayfarerBay> Plan(',b'    static TArray<FWayfarerBay> LegacyPlan449(const WFData::Map& D);\n    static TArray<FWayfarerBay> Plan(')
            if row['path']=='Private/WayfarerCargo.cpp':data+=b'\n'+(HERE/'legacy-plan.inl').read_bytes()
            changes[q]=data;times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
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
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'layout',out)
            assert report.is_file(),'Native report missing'
            shutil.copy2(report,out/'native.json');report.unlink();r=read(out/'native.json')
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
    write(E/'native-current.json',dict(task='MAIN449',passed=True,folder=str(out),productionSourceHashes=hashes,candidate=candidate,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,limits=scope))
    print('Vessel packing and real K01 transaction queue accepted; host restored. No playable C03 or GPU claim.',flush=True)
if __name__=='__main__':main()
