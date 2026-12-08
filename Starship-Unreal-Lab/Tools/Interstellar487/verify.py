"""Isolated session/storage roundtrip. No GPU, production write or user save access."""
import ctypes, datetime, os, shutil, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
E = L/'Automation/Evidence/Interstellar487'
SRC = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
sys.path[:0] = [str(L/'Tools'), str(L/'Tools/World279')]
import native as runner
from Session370.capture import read, write, sha, sources
from Workflow.resource_budget import reserve, check_ubt_trace_access
from Workflow.plan import create


def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    host = runner.HOST
    runner.idle(host)
    harness = host/SRC/'Private/WayfarerProcessing268AuditCommandlet.cpp'
    assert (host/'processing268-marker.json').is_file()
    assert sha(harness) == sha(L/'Tools/Processing268'/harness.name)
    baseline = read(HERE/'baseline.json')
    assert all(sha(L/SRC/name) == value for name, value in baseline.items()), 'Production changed: review candidate'
    out = E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    before_sources = sources()
    write(out/'source-hashes.json', before_sources)
    changes, times = {}, {}
    for p in (L/SRC).rglob('*'):
        if p.suffix not in ('.h', '.cpp', '.inl', '.cs'): continue
        q = host/SRC/p.relative_to(L/SRC)
        if not q.exists() or sha(q) != sha(p):
            changes[q] = p.read_bytes()
            times[q] = (p.stat().st_atime_ns, p.stat().st_mtime_ns)
    candidate = sorted(p for p in (HERE/'candidate').rglob('*') if p.suffix in ('.h', '.cpp'))
    for p in candidate:
        name = p.relative_to(HERE/'candidate').as_posix()
        assert name in baseline or not (L/SRC/name).exists(), 'Unreviewed override'
        q = host/SRC/name
        changes[q] = p.read_bytes()
        times[q] = (p.stat().st_atime_ns, p.stat().st_mtime_ns)
    changes[harness] = (HERE/'probes.cpp').read_bytes()
    for name in ('SourceData/domain-unity-oracle.json', 'Automation/Fixtures/catalog-legacy-v1.json'):
        changes[host/name] = (L/name).read_bytes()
    identity = {str(p.relative_to(L)): sha(p) for p in [*candidate, HERE/'probes.cpp', HERE/'verify.py', HERE/'baseline.json']}
    write(out/'candidate-hashes.json', identity)
    prior=read(L/'Automation/Evidence/Interstellar486/native-current.json')
    reused={}
    for name,value in prior['candidateHashes'].items():
        if '/candidate/' in name.replace('\\','/'):
            relative=name.replace('\\','/').split('/candidate/',1)[1]
            assert sha(HERE/'candidate'/relative)==value, 'MAIN486 changed: do not reuse its checks'
    for name in ('review.json','native-current.json'):
        p=L/'Automation/Evidence/Interstellar486'/name
        reused[name]=dict(path=str(p),sha256=sha(p))
    write(out/'reused-session-storage.json',reused)
    write(E/'test-plan.json', create(list(identity), task='MAIN487', test_only=True, impacts=('core','transaction','navigation'),
        scope_review='Isolated navigation adapter only; inherited Session/SaveStore/core files byte-identical to MAIN486 and receipts reused. Actual gameplay C/X and local flight, pause/panels, checkpoint rejection/retry, fresh-process return, callback clearance and representative same-system route. No physical meshes, GPU, new equipment prices, production installation or publication.'))
    prior_journey=L/'Automation/Evidence/Interstellar486/native/20261112-144743-657016'
    seed=prior_journey/'before-jump.json'
    fixture = host/'Automation/Verification'/('save_interstellar487_'+out.name)
    write(out/'inputs.json', dict(seed=dict(path=str(seed),sha256=sha(seed)),
        fixture=str(fixture)))
    env = dict(os.environ, WAYFARER_COMMANDLET='1', WF487_FIXED='MAIN487', WF487_OUT=str(out),
        WF487_FIXTURE=str(fixture), WF487_SEED=str(seed), DOTNET_CLI_TELEMETRY_OPTOUT='1', PYTHONDONTWRITEBYTECODE='1')
    engine, project = runner.base.ENGINE, str(host/'HostProject.uproject')
    command = [str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),
        str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE',
        '-NoUBTMakefiles','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    print(out, flush=True)
    with reserve('build', timeout=60, three_action_compile=True):
        before = {p:p.read_bytes() if p.exists() else None for p in changes}
        stamps = {p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        backup = out/'host-rollback'; backup.mkdir()
        binaries = [p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries)>=3
        for p in binaries: shutil.copy2(p,backup/p.name)
        makefile=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        had_makefile=makefile.is_file()
        if had_makefile:shutil.copy2(makefile,out/'prior-Makefile.bin')
        try:
            for p,data in changes.items():
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            makefile.unlink(missing_ok=True)
            if runner.hidden(command,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            for phase in ('native','outbound_reopen','return_reopen'):
                env['WF487_PHASE']=phase
                result=runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,phase,out)
                receipt=out/(phase+'-result.json')
                assert result==0 and receipt.is_file() and read(receipt)['passed'], str(receipt)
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
            if had_makefile:shutil.copy2(out/'prior-Makefile.bin',makefile)
            else:makefile.unlink(missing_ok=True)
            write(out/'host-restored.json',dict(passed=all(p.read_bytes()==data if data is not None else not p.exists() for p,data in before.items()),
                binaries={str(p):sha(p) for p in binaries}))
    assert before_sources==sources()
    assert identity=={name:sha(L/name) for name in identity}
    write(E/'native-current.json',dict(passed=True,folder=str(out),candidateHashes=identity,
        productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Gameplay corridor navigation checks finished; isolated host restored.',flush=True)


if __name__=='__main__':main()
