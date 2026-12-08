"""One narrow native map run; no GPU, player data or production modification."""
import ctypes,datetime,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;E=L/'Automation/Evidence/Cabin481'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/World279')]
import native as runner
from Session370.capture import read,write,sha,sources
from Workflow.resource_budget import reserve,check_ubt_trace_access

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host);src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    harness=host/src/'Private/WayfarerProcessing268AuditCommandlet.cpp'
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(L/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp')
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True);print(out,flush=True)
    hashes=sources();write(out/'source-hashes.json',hashes);changes={};times={}
    for p in (L/src).rglob('*'):
        if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
        q=host/src/p.relative_to(L/src)
        if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    for row in read(H/'overlay.json')['files']:
        assert sha(L/src/row['path'])==row['productionSHA256']
        p=H/'candidate'/row['path'];assert sha(p)==row['candidateSHA256']
        q=host/src/row['path'];changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
    write(out/'overlay.json',read(H/'overlay.json'))
    bindings=L/'Content/Vessels/C03/bindings.json'
    assets=[L/'Content'/ (m['path'].removeprefix('/Game/').split('.')[0]+'.uasset') for m in read(bindings)['scene']['meshes']]
    assets += [L/'Content/Plume330'/ (n+'.uasset') for n in ('M_K01_Exhaust','SM_GP008_ThrustCone','T_GP008_thrust')]
    assets.append(bindings)
    assets += [L/n for n in read(L/'Automation/Evidence/Materials480/asset-install.json')['files']]
    assets.append(L/'Config/DefaultGame.ini')
    for name in ('World428','Relay435','Station434'):
        assets += [p for p in (L/'Content'/name).rglob('*') if p.is_file()]
    assets=list(dict.fromkeys(assets))
    for p in assets:
        assert p.is_file(),p
        q=host/p.relative_to(L)
        if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes()
    changes[harness]=(H/'harness.cpp').read_bytes();shutil.copy2(H/'harness.cpp',out/'harness.cpp')
    write(out/'assets.json',{str(p):sha(p) for p in assets})
    before={p:p.read_bytes() if p.exists() else None for p in changes};stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
    journal=[]
    for n,(p,data) in enumerate(before.items()):
        b=out/'source-before'/f'{n:04d}.bin' if data is not None else None
        if b:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(data)
        journal.append(dict(path=str(p),backup=str(b) if b else None,sha256=sha(b) if b else None))
    write(out/'restore-journal.json',dict(host=str(host),source=journal))
    backup=out/'host-rollback';backup.mkdir()
    binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()];assert len(binaries)>=3
    for p in binaries:shutil.copy2(p,backup/p.name)
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject');makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
    command=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',WF481_OUT=str(out),WF481_SEED=str(L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'),
        WF481_BINDINGS=str(H/'candidate/bindings.json'),WF481_FIXTURE=str(host/'Automation/Verification'/('save_cabin481_'+uuid.uuid4().hex)),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
    if '--emergency-only' in sys.argv:
        prior=E/'native/20261112-125123-108987'
        receipt=read(prior/'native.json')
        assert [r['name'] for r in receipt['checks'] if not r['passed']]==['existing emergency rule reaches all C03 lights']
        assert read(prior/'overlay.json')==read(H/'overlay.json') and read(prior/'host-restored.json')['passed']
        write(out/'reused-checks.json',dict(path=str(prior/'native.json'),sha256=sha(prior/'native.json'),scope='All passed positions/photometry/root following/save and actual switch tests; only emergency colour probe. Existing cabin Hex uses linear FF995E, not sRGB FF995E; legacy Apply also cannot consume C03 four-bay cargo. Exact encoded colour and actual values recorded.'))
        env['WF481_EMERGENCY_ONLY']='1'
    with reserve('build',timeout=60,three_action_compile=True):
        try:
            for p,data in changes.items():
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if makefile.is_file():shutil.copy2(makefile,out/'prior-Makefile.bin');makefile.unlink()
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,'native',out)
            assert (out/'native.json').is_file(),'Native report missing'
            receipt=read(out/'native.json');write(E/'native-current.json',dict(folder=str(out),passed=receipt['passed'],exitCode=result))
            assert result==0 and receipt['passed'],[r['name'] for r in receipt['checks'] if not r['passed']]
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
            write(out/'host-restored.json',dict(passed=all((p.exists() and p.read_bytes()==data) if data is not None else not p.exists() for p,data in before.items()),binaries={str(p):sha(p) for p in binaries}))
    assert hashes==sources();print('Native cabin lighting checks passed; production and host restored.',flush=True)

if __name__=='__main__':main()
