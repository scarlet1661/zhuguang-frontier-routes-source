"""One focused geometry run, ordinary hidden NullRHI, disk-backed restoration."""
import ctypes,datetime,os,shutil,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel458'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279')]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Workflow.plan import create
def main():
    rover=False
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp';harness=host/src/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    hashes=sources();out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    write(out/'production-source-hashes.json',hashes)
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN458',test_only=True,
        scope_review='C03 two cooling service contact poses, interrupted/released work and return. Reuse prior navigation/geometry; no gameplay repair progress, saves or GPU.'))
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    assets=read(LAB/'Automation/Evidence/Vessel452/native/assets.json')['meshes'] | read(LAB/'Automation/Evidence/Vessel454/native/assets.json')['meshes'] | read(LAB/'Automation/Evidence/Vessel455/repair-native/assets.json')['meshes']
    changes={};times={}
    for p in (LAB/src).rglob('*'):
        if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
        q=host/src/p.relative_to(LAB/src)
        if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for p in (LAB/'Tools/Vessel456/candidate').rglob('*'):
        if p.is_file():q=host/src/p.relative_to(LAB/'Tools/Vessel456/candidate');changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for p in (HERE/'candidate').rglob('*'):
        if p.is_file():q=host/src/p.relative_to(HERE/'candidate');changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for name,info in assets.items():
        p=Path(info['path']);assert sha(p)==info['sha256'];q=host/p.relative_to(LAB/'Automation/Work/Release382Assets')
        assert not q.exists();changes[q]=p.read_bytes()
    testSource=HERE/'harness.cpp'
    changes[harness]=testSource.read_bytes();(out/'harness.cpp').write_bytes(changes[harness])
    write(out/'input-hashes.json',dict(candidate={p.relative_to(HERE).as_posix():sha(p) for p in (HERE/'candidate').rglob('*') if p.is_file()},
        sites=sha(E/'sites.json'),reusedCandidate={str(p):sha(p) for p in (LAB/'Tools/Vessel456/candidate').rglob('*') if p.is_file()},scene=sha(LAB/'Automation/Evidence/Vessel455/repair-scene.json'),oracles=sha(LAB/'Automation/Evidence/Vessel455/repair-oracles.json'),harness=sha(testSource),bindings=sha(LAB/'SourceData/runtime-cargo-bindings.json')))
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
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF458_OUT=str(out),WF458_SCENE=str(LAB/'Automation/Evidence/Vessel455/repair-scene.json'),WF458_ORACLES=str(LAB/'Automation/Evidence/Vessel455/repair-oracles.json'),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    env['WF458_SITES']=str(E/'sites.json')
    env['WF458_RECOVERY_ONLY']='1' if '--recovery-only' in sys.argv else '0'
    env['WF458_ROUTES']=str(E/'routes.json')
    env['WF458_BINDINGS']=str(LAB/'SourceData/runtime-cargo-bindings.json')
    with reserve('build',timeout=60,three_action_compile=True):
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            if '--compile-only' in sys.argv:
                write(E/'compile-current.json',dict(task='MAIN458',passed=True,folder=str(out),inputs=read(out/'input-hashes.json'),productionSourceHashes=hashes,scope='Final caller delegates yield exactly once; no native scenario rerun.'))
                print('Compile-only passed; native evidence reused by narrow caller diff',flush=True)
                return
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'robot',out)
            assert (out/'native.json').exists(),'Native report missing'
            receipt=read(out/'native.json');assert result in (0,7)
            write(E/'native-current.json',dict(task='MAIN458',passed=receipt['passed'],folder=str(out),productionSourceHashes=hashes,inputs=read(out/'input-hashes.json'),installed=False,gpuVerified=False))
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
