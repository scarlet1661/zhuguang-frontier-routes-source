"""Exercise the real C03 pump job and existing work pose, without a GPU."""
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
E = L / 'Automation/Evidence/Pump524'
sys.path[:0] = [str(L / 'Tools'), str(L / 'Tools/World279')]
import native as runner
from Workflow.resource_budget import reserve, check_ubt_trace_access
from Workflow.plan import create


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text('utf-8-sig'))


def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    station = 'pump'
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    host = runner.HOST
    runner.idle(host)
    assert (host / 'processing268-marker.json').is_file()
    out = E / 'native' / datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    print(out, flush=True)
    src = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    changes = {}
    inputs = {}

    def stage(source, rel, expected=None):
        source = Path(source)
        if expected:
            assert sha(source) == expected, source
        target = host / rel
        assert target.resolve().is_relative_to(host.resolve()) and not target.is_symlink()
        data = source.read_bytes()
        inputs[str(source)] = hashlib.sha256(data).hexdigest()
        if not target.exists() or target.read_bytes() != data:
            changes[target] = data

    for p in (L / src).rglob('*'):
        if p.suffix in ('.h', '.cpp', '.inl', '.cs'):
            stage(p, src / p.relative_to(L / src))
    stage(HERE / 'native.cpp', src / 'Private/WayfarerProcessing268AuditCommandlet.cpp')
    asset_host = L / 'Automation/Work/Release382Assets'
    assets = read(L / 'Automation/Evidence/Joints522/ordinary-assets.json')
    for row in assets['meshes'] + [assets['bindings']]:
        stage(row['source'], row['target'], row['sha256'])
    for rel, expected in assets['dependencies'].items():
        source = next((p for p in (L / rel, asset_host / rel, host / rel)
                       if p.is_file() and sha(p) == expected), None)
        assert source, rel
        stage(source, rel, expected)
    for p in (L / 'Content/Robot239').rglob('*.uasset'):
        stage(p, p.relative_to(L))
    for rel in ('Config/DefaultGame.ini', 'SourceData/runtime-cargo-bindings.json'):
        stage(L / rel, rel)
    # Current runtime initializes these installed scenes even for a haven fixture.
    region = read(L / 'Automation/Evidence/Outer429/build-inputs.json')
    assert region['passed'] and region['geometryUnchanged']
    for rel, expected in region['assets'].items():
        stage(Path(region['assetHost']) / rel, rel, expected)
    stage(region['manifest'], 'Content/World428/Data/assembly.json', region['manifestSHA256'])
    for task, prefix in (('Station434', 'Station434'), ('Relay435', 'Relay435')):
        accepted = read(L / f'Automation/Evidence/{task}/assets/reload.json')
        assert accepted['passed']
        for rel, expected in accepted['assets'].items():
            stage(L / 'Automation/Work/Exterior427Assets' / rel, rel, expected)
    stage(L / 'Automation/Evidence/Station434/assets/assembly.json', 'Content/Station434/Data/assembly.json')
    industrial = read(L / 'Automation/Evidence/Review504/asset-integration.json')
    for rel, expected in {**industrial['assets'], **industrial['data']}.items():
        stage(L / rel, rel, expected)
    seed = L / 'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    assert sha(seed) == '12c37bf6c267f962d4eb02a54e7602e7bd48db14a800be2a8b00d1c702a93a1f'
    write(out / 'inputs.json', inputs)
    write(out / 'scope.json', dict(station=station, actualCampaignDispatch=False,
          purpose='Real pump job and pose; native fixed delta, no GPU or actual UI-input claim.'))
    write(E / 'contact-plan.json', create(
        ['Tools/Pump524/native.py', 'Tools/Pump524/native.cpp', 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEngineerPawn.cpp', 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerEngineerPawn.h'], task='MAIN524',
        test_only=True, impacts=['navigation'], scope_review=
        'Current C03 pump job, actual mover, work pose, pause, completion and player takeover; '
        'Independent synthetic session transactions only. Preserve all repair rules and accepted geometry/materials.'))
    before = {p: (p.read_bytes() if p.exists() else None) for p in changes}
    stamps = {p: (p.stat().st_atime_ns, p.stat().st_mtime_ns) for p in changes if p.exists()}
    journal = []
    for n, (p, data) in enumerate(before.items()):
        backup = out / 'rollback' / f'{n:04d}.bin'
        if data is not None:
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(data)
        journal.append(dict(path=str(p), backup=str(backup) if data is not None else None,
                            sha256=sha(backup) if data is not None else None, times=stamps.get(p)))
    binaries = [p for p in [*(host / 'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),
                           host / 'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
    assert len(binaries) >= 3
    for p in binaries:
        q = out / 'binaries' / p.name
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, q)
    makefile = host / 'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
    if makefile.exists():
        shutil.copy2(makefile, out / 'Makefile.bin')
    write(out / 'restore-journal.json', dict(host=str(host), files=journal,
          binaries=[dict(path=str(p), backup=str(out / 'binaries' / p.name), sha256=sha(p)) for p in binaries]))
    engine = runner.base.ENGINE
    env = dict(os.environ, WAYFARER_COMMANDLET='1', WAYFARER_PROCESSING268_FIXED='MAIN268',
               WF524_FIXED='C03-pump-job', WF524_OUT=str(out), WF524_SEED=str(seed), WF524_STATION=station,
               WF524_FIXTURE=str(host / 'Automation/Verification' / ('save_pump524_' + out.name)),
               DOTNET_CLI_TELEMETRY_OPTOUT='1', PYTHONDONTWRITEBYTECODE='1')
    build = [str(engine / 'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),
             str(engine / 'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
             'UnrealEditor', 'Win64', 'Development', '-Project=' + str(host / 'HostProject.uproject'),
             '-NoHotReload', '-NoUBA', '-NoXGE', '-NoUBTMakefiles', '-ForceHeaderGeneration',
             '-MaxParallelActions=3', '-log=' + str(out / 'ubt.log')]
    # Same explicitly hashed inputs from our immediately preceding successful
    # compile may retain an earlier mtime; only the changed harness recompiles.
    prior = next((p for p in sorted([*(E / 'native').iterdir(), *(L / 'Automation/Evidence/Cabin523/contact-native').iterdir()], key=lambda p:p.name, reverse=True)
                  if p != out and (p / 'compile-safety.json').is_file()
                  and read(p / 'compile-safety.json')['exitCode'] == 0
                  and (p / 'host-restored.json').is_file()), None)
    old_inputs = read(prior / 'inputs.json') if prior else {}
    old_time = (prior / 'inputs.json').stat().st_mtime_ns if prior else None
    old_staged = read(prior / 'staged-files.json') if prior and (prior / 'staged-files.json').exists() else {}
    source_for_target = {host / src / p.relative_to(L / src): p for p in (L / src).rglob('*') if p.is_file()}
    source_for_target[host / src / 'Private/WayfarerProcessing268AuditCommandlet.cpp'] = HERE / 'native.cpp'
    with reserve('build', timeout=60, three_action_compile=True):
        try:
            for p, data in changes.items():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
                source = source_for_target.get(p)
                if source and old_inputs.get(str(source)) == hashlib.sha256(data).hexdigest():
                    previous_input = old_staged.get(str(p), {})
                    # A receipt can be newer than reused objects. Preserve the
                    # actual staged time instead of refreshing it to receipt time.
                    stamp = previous_input.get('mtimeNs', old_time)
                    os.utime(p, ns=(p.stat().st_atime_ns, stamp))
            write(out / 'staged-files.json', {str(p): dict(sha256=sha(p), mtimeNs=p.stat().st_mtime_ns) for p in changes})
            makefile.unlink(missing_ok=True)
            code = runner.hidden(build, host, env, 'compile', out)
            if code:
                raise RuntimeError('Native compile failed: ' + str(out / 'ubt.log'))
            code = runner.hidden([str(engine / 'Binaries/Win64/UnrealEditor-Cmd.exe'),
                str(host / 'HostProject.uproject'), '-run=WayfarerProcessing268Audit', *runner.FLAGS],
                host, env, 'contact', out)
            assert code in (0, 7) and (out / 'contact.json').is_file(), 'Missing native contact report'
            result = read(out / 'contact.json')
            write(E / 'native-current.json', dict(folder=str(out), station=station, passed=result['passed'],
                  gpuVerified=False, candidateRuntimeChanged=True, inputs=inputs))
            print(json.dumps(result, ensure_ascii=False), flush=True)
        finally:
            for p, data in before.items():
                if data is None:
                    p.unlink(missing_ok=True)
                else:
                    p.write_bytes(data)
                    os.utime(p, ns=stamps[p])
            for p in binaries:
                shutil.copy2(out / 'binaries' / p.name, p)
                assert sha(p) == sha(out / 'binaries' / p.name)
            if (out / 'Makefile.bin').exists():
                shutil.copy2(out / 'Makefile.bin', makefile)
            assert all((p.read_bytes() == data if data is not None else not p.exists())
                       for p, data in before.items())
            write(out / 'host-restored.json', dict(passed=True, changedPaths=len(changes),
                  productionSourcesUntouched=all(sha(p) == digest for p, digest in inputs.items())))


if __name__ == '__main__':
    main()
