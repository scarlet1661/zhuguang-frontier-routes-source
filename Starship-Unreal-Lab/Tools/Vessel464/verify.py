"""Normal-map vessel composition, ordinary hidden NullRHI, disk-backed restoration."""
import ctypes,datetime,os,shutil,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel464'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279')]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create
def main():
    from prepare import build
    build()
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    hashes=sources();out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes)
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN464',test_only=True,impacts=['ui','transaction'],
        scope_review='C03 mounted equipment terminal kit issue/return, actual reject-write/retry, physical diagnostic repair and second-process restoration. C03 deck uses source-derived cargo bays and mounted stations. Reuse accepted MAIN463 UI and transactions; no schema or economic changes. Visual pixels and ordinary client pending.'))
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    assets={}
    for path in ('Vessel452/native','Vessel454/native','Vessel455/repair-native','Vessel456/support-native','Vessel457/carriage-native','Vessel460/cockpit-native','Vessel460/windshield-native','Vessel461/liner-native'):
        assets.update(read(LAB/('Automation/Evidence/'+path+'/assets.json'))['meshes'])
    assets['baselineHull']=read(LAB/'Automation/Evidence/Vessel454/native/assets.json')['meshes']['SM_C03_Hull.uasset']
    assets['baselineInterior']=read(LAB/'Automation/Evidence/Vessel460/cockpit-native/assets.json')['meshes']['SM_C03_Interior.uasset']
    changes={};times={}
    for p in (LAB/src).rglob('*'):
        if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
        q=host/src/p.relative_to(LAB/src)
        if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for p in (HERE/'candidate').rglob('*'):
        if p.is_file():q=host/src/p.relative_to(HERE/'candidate');changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for name,info in assets.items():
        p=Path(info['path']);assert sha(p)==info['sha256'];q=host/p.relative_to(LAB/'Automation/Work/Release382Assets')
        assert not q.exists();changes[q]=p.read_bytes()
    changes[host/'Content/Vessels/C03/bindings.json']=(E/'bindings.json').read_bytes()
    # Audit instrumentation is staged only, never part of the candidate or release.
    ui=host/src/'Private/WayfarerClientHUD.cpp'
    uiSource=changes[ui].decode('utf8')
    uiSource=uiSource.replace('if(!WFPackageAudit::Requested())return false;RefreshStructure();auto Found=AuditButtons.Find(Caption);','if(!IsRunningCommandlet())return false;RefreshStructure();auto Found=AuditButtons.Find(Caption);',1)
    uiSource=uiSource.replace('    Map AuditPursuit404()const{',(LAB/'Tools/Vessel463/ui-audit.inl').read_text('utf8')+'\n    Map AuditPursuit404()const{',1)
    uiSource+='\n'+(LAB/'Tools/Vessel463/ui-audit-export.inl').read_text('utf8')
    changes[ui]=uiSource.encode()
    service_only=False
    testSource=HERE/('service-harness.cpp' if service_only else 'harness.cpp')
    changes[harness]=testSource.read_bytes();(out/'harness.cpp').write_bytes(changes[harness])
    write(out/'input-hashes.json',dict(candidate={p.relative_to(HERE).as_posix():sha(p) for p in (HERE/'candidate').rglob('*') if p.is_file()},
        mounts=sha(LAB/'Automation/Evidence/Vessel460/bindings.json'),scene=sha(E/'bindings.json'),harness=sha(testSource),bindings=sha(LAB/'SourceData/runtime-cargo-bindings.json')))
    before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
    journal=[]
    for n,(p,data) in enumerate(before.items()):
        name=f'source-before/{n:04d}.bin' if data is not None else None
        if name:b=out/name;b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(data)
        journal.append(dict(path=str(p),backup=name,sha256=sha(out/name) if name else None,timestamps=stamps.get(p)))
    write(out/'restore-journal.json',dict(host=str(host),source=journal))
    binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()];assert len(binaries)>=3
    for p in binaries:shutil.copy2(p,backup/p.name)
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject');makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF464_OUT=str(out),WF464_SCENE=str(E/'scene.json'),WF464_SEED=str(Path(read(LAB/'Automation/Evidence/Shipbuilding450/native-current.json')['folder'])/'ready.json'),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-ForceHeaderGeneration','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    env['WF464_MOUNTS']=str(LAB/'Automation/Evidence/Vessel460/bindings.json')
    env['WF464_SEED']=str(LAB/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json')
    env['WF464_LEGACY_ONLY']='1' if '--legacy-only' in sys.argv else '0'
    env['WF464_ORBIT_ONLY']='1' if '--orbit-only' in sys.argv else '0'
    env['WF464_ROUTES']=str(LAB/'Automation/Evidence/Vessel455/routes.json')
    env['WF464_BINDINGS']=str(E/'bindings.json')
    env['WF464_FIXTURE']=str(host/'Automation/Verification'/('save_vessel463_'+out.name))
    env['WF464_PHASE']='first'
    env['WF464_BUILD_SEEDS']=read(LAB/'Automation/Evidence/Shipbuilding450/native-current.json')['folder']
    env['WF464_SUPPLY_SEED']=str(Path(read(LAB/'Automation/Evidence/Specialization437/native-current.json')['journeyFolder'])/'before-fit.json')
    env['WF464_LOCAL_ONLY']='1' if '--local-only' in sys.argv else '0'
    env['WF464_ROBOT_ONLY']='1' if '--robot-only' in sys.argv else '0'
    env['WF464_FLIGHT_ONLY']='1' if '--flight-only' in sys.argv else '0'
    previous=next((p for p in sorted((E/'native').iterdir(),reverse=True) if p!=out and (p/'staged-files.json').is_file()),LAB/'Automation/Evidence/Vessel463/native/20261111-175141-364512')
    staged=read(previous/'staged-files.json') if previous else {}
    with reserve('build',timeout=60,three_action_compile=True):
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                # Same candidate as the completed preceding compile. Source timestamps
                # allow its unchanged objects to be reused; the changed harness is fresh.
                old=staged.get(str(p));
                if old and old['sha256']==sha(p):os.utime(p,ns=(p.stat().st_atime_ns,old['mtime']))
            write(out/'staged-files.json',{str(p):dict(sha256=sha(p),mtime=p.stat().st_mtime_ns) for p in changes})
            if makefile.is_file():shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            write(E/'compiled-inputs.json',read(out/'input-hashes.json'))
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'instruments',out)
            assert (out/'native.json').exists(),'Native report missing'
            receipt=read(out/'native.json');assert result in (0,7)
            if receipt['passed'] and not service_only and not any(x in sys.argv for x in ('--local-only','--robot-only')):
                env['WF464_PHASE']='reopen'
                r2=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'reopen',out)
                assert r2==0 and read(out/'reopen.json')['passed']
            write(E/'native-current.json',dict(task='MAIN464',passed=receipt['passed'],folder=str(out),productionSourceHashes=hashes,inputs=read(out/'input-hashes.json'),installed=False,gpuVerified=False))
            print(dict(exitCode=result,passed=receipt['passed'],failed=[x['name'] for x in receipt['checks'] if not x['passed']]),flush=True)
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
