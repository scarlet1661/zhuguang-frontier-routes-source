"""One focused geometry run, ordinary hidden NullRHI, disk-backed restoration."""
import ctypes,datetime,os,shutil,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel457'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279')]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create
def main():
    cargo='--cargo-support' in sys.argv
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    hashes=sources();out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes)
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN457',test_only=True,
        impacts=('navigation',),scope_review='Port-local native whole-vessel clearance only. Closed-door and original-height controls; no save, GPU or cargo repeats.'))
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    assets=read(LAB/'Automation/Evidence/Vessel452/native/assets.json')['meshes'] | read(LAB/'Automation/Evidence/Vessel454/native/assets.json')['meshes'] | read(LAB/'Automation/Evidence/Vessel455/repair-native/assets.json')['meshes']
    if cargo:assets|=read(LAB/'Automation/Evidence/Vessel456/support-native/assets.json')['meshes']|read(E/'carriage-native/assets.json')['meshes']
    changes={};times={}
    for p in (LAB/src).rglob('*'):
        if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
        q=host/src/p.relative_to(LAB/src)
        if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for folder in [LAB/'Tools/Vessel456/candidate',HERE/'candidate']:
        for p in folder.rglob('*'):
            if p.is_file():
                q=host/src/p.relative_to(folder);changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for name,info in assets.items():
        p=Path(info['path']);assert sha(p)==info['sha256'];q=host/p.relative_to(LAB/'Automation/Work/Release382Assets')
        assert not q.exists();changes[q]=p.read_bytes()
    for port in read(E/'ports.json')['ports']:
        for row in port.get('contacts',[]):
            p=Path(row['assetFile']);assert sha(p)==row['sha256'];q=host/p.relative_to(LAB)
            if not q.exists() or sha(q)!=sha(p):changes[q]=p.read_bytes()
    testSource=HERE/('harness-cargo.cpp' if cargo else 'harness.cpp')
    changes[harness]=testSource.read_bytes();(out/'harness.cpp').write_bytes(changes[harness])
    write(out/'input-hashes.json',dict(candidate={p.relative_to(HERE).as_posix():sha(p) for p in (HERE/'candidate').rglob('*') if p.is_file()},
        ports=sha(E/'ports.json'),reusedCandidate={str(p):sha(p) for p in (LAB/'Tools/Vessel456/candidate').rglob('*') if p.is_file()},scene=sha(LAB/'Automation/Evidence/Vessel455/repair-scene.json'),oracles=sha(LAB/'Automation/Evidence/Vessel455/repair-oracles.json'),harness=sha(testSource),bindings=sha(LAB/'SourceData/runtime-cargo-bindings.json')))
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
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF457_OUT=str(out),WF457_SCENE=str(LAB/'Automation/Evidence/Vessel455/repair-scene.json'),WF457_ORACLES=str(LAB/'Automation/Evidence/Vessel455/repair-oracles.json'),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    env['WF457_PORTS']=str(E/'ports.json')
    env['WF457_PLACEMENT_ONLY']='1' if '--placements-only' in sys.argv else '0'
    if cargo:
        env['WF457_LOAD_ONLY']='1' if '--load-only' in sys.argv else '0'
        env['WF457_SCENE']=str(E/'support-scene.json')
        env['WF457_ROUTES']=str(LAB/'Automation/Evidence/Vessel455/routes.json')
        env['WF457_BINDINGS']=str(LAB/'SourceData/runtime-cargo-bindings.json')
        inputs=read(out/'input-hashes.json');inputs.update(scene=sha(E/'support-scene.json'),routes=sha(Path(env['WF457_ROUTES'])))
        write(out/'input-hashes.json',inputs)
    with reserve('build',timeout=60,three_action_compile=True):
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'berth',out)
            assert (out/'native.json').exists(),'Native report missing'
            receipt=read(out/'native.json');assert result in (0,7)
            write(E/('cargo-native-current.json' if cargo else 'native-current.json'),dict(task='MAIN457',passed=receipt['passed'],folder=str(out),productionSourceHashes=hashes,inputs=read(out/'input-hashes.json'),installed=False,gpuVerified=False))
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
