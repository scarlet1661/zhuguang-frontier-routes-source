"""Compile/run only the corridor candidate in the existing protected NullRHI host."""
import ctypes, datetime, hashlib, os, shutil, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
E = L / 'Automation/Evidence/Interstellar485'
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
    template = L/'Tools/Processing268'/harness.name
    assert (host/'processing268-marker.json').is_file() and sha(harness) == sha(template)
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
    candidate = list((HERE/'candidate').rglob('*.h')) + list((HERE/'candidate').rglob('*.cpp'))
    for p in candidate:
        q = host/SRC/p.relative_to(HERE/'candidate')
        assert not (L/SRC/p.relative_to(HERE/'candidate')).exists(), 'Not an additive isolated candidate'
        changes[q] = p.read_bytes()
    changes[harness] = (HERE/'probes.cpp').read_bytes()
    identity = {str(p.relative_to(L)): sha(p) for p in [*candidate, HERE/'probes.cpp', HERE/'verify.py']}
    write(out/'candidate-hashes.json', identity)
    routing_only = '--routing-only' in sys.argv
    if routing_only:
        prior = E/'native/20261112-141635-468029'
        old = read(prior/'candidate-hashes.json')
        # Reuse state/reopen evidence only if removing the new routing API
        # reconstructs the exact previously tested core bytes.
        for suffix in ('Public/WayfarerInterstellar.h','Private/WayfarerInterstellar.cpp'):
            p = HERE/'candidate'/suffix
            raw = p.read_bytes()
            if p.suffix == '.h':
                raw = raw.replace(b'#include "WayfarerStellarTransit.h"\n',b'')
                a=raw.index(b'WAYFARERRUNTIME_API FString SystemForPort(')
                b=raw.index(b'WAYFARERRUNTIME_API bool Valid(',a)
            else:
                raw = raw.replace(b'#include "WayfarerQuantumNavigation.h"\n',b'')
                a=raw.index(b'FString WFInterstellar::SystemForPort(')
                b=raw.index(b'bool WFInterstellar::Valid(',a)
            raw=raw[:a]+raw[b:]
            assert hashlib.sha256(raw).hexdigest()==old[str(p.relative_to(L))], 'Previously tested core changed'
        reused={}
        for name in ('native-result.json','reopen-result.json','host-restored.json'):
            assert read(prior/name)['passed']
            reused[name]=dict(path=str(prior/name),sha256=sha(prior/name))
        write(out/'reused-state-checks.json',reused)
    write(E/'test-plan.json', create(list(identity), task='MAIN485', test_only=True, impacts=('navigation',),
        scope_review='Additive isolated corridor core, no campaign migration or live callers. Native outbound/return, pause, pre-entry cancellation, exact crossing boundary, one arrival edge and separate JSON checkpoint fresh-process recovery. Production sources and all installed assets unchanged; admission/economy/scenes/GPU are not covered.'))
    env = dict(os.environ, WAYFARER_COMMANDLET='1', WF485_FIXED='MAIN485', WF485_OUT=str(out),
        DOTNET_CLI_TELEMETRY_OPTOUT='1', PYTHONDONTWRITEBYTECODE='1')
    engine = runner.base.ENGINE
    project = str(host/'HostProject.uproject')
    cmd = [str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),
        str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        'UnrealEditor', 'Win64', 'Development', '-Project='+project, '-NoHotReload', '-NoUBA', '-NoXGE',
        '-NoUBTMakefiles', '-MaxParallelActions=3', '-log='+str(out/'ubt.log')]
    print(out, flush=True)
    with reserve('build', timeout=60, three_action_compile=True):
        before = {p: p.read_bytes() if p.exists() else None for p in changes}
        stamps = {p: (p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        backup = out/'host-rollback'; backup.mkdir()
        binaries = [p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'), host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries) >= 3
        for p in binaries: shutil.copy2(p, backup/p.name)
        makefile = host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
        had_makefile = makefile.is_file()
        if had_makefile: shutil.copy2(makefile,out/'prior-Makefile.bin')
        try:
            for p, data in changes.items():
                p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
                if p in times: os.utime(p,ns=times[p])
            makefile.unlink(missing_ok=True)
            if runner.hidden(cmd,host,env,'compile',out): raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            for phase in (('routing',) if routing_only else ('native','reopen','routing')):
                env['WF485_PHASE'] = phase
                result = runner.hidden([str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS],host,env,phase,out)
                receipt = out/(phase+'-result.json')
                assert result == 0 and receipt.is_file() and read(receipt)['passed'], str(receipt)
        finally:
            for p,data in before.items():
                if data is None: p.unlink(missing_ok=True)
                else: p.write_bytes(data); os.utime(p,ns=stamps[p])
            for p in binaries:
                for attempt in range(20):
                    try: shutil.copy2(backup/p.name,p); break
                    except OSError:
                        if attempt==19: raise
                        time.sleep(.5)
                assert sha(p) == sha(backup/p.name)
            if had_makefile: shutil.copy2(out/'prior-Makefile.bin',makefile)
            else: makefile.unlink(missing_ok=True)
            write(out/'host-restored.json',dict(passed=all(p.read_bytes()==data if data is not None else not p.exists() for p,data in before.items()),
                binaries={str(p):sha(p) for p in binaries}))
    assert before_sources == sources()
    assert identity == {name: sha(L/name) for name in identity}
    write(E/'native-current.json',dict(passed=True,folder=str(out),candidateHashes=identity,
        productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Corridor native and fresh-process checks passed; host restored.',flush=True)


if __name__ == '__main__': main()
