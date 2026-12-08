"""Run the complete client-integration commandlet in the bridge's ordinary cook host."""
import datetime
import os
from pathlib import Path
import shutil
import sys

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / 'Tools/UI298'))
import release
sys.path.insert(0, str(lab / 'Tools/World279'))
import native
from Workflow.acceptance import validate_plan


def main(base=None, *, version=637, normal_dir='normal', compile_editor=False, editor_receipt=None, extra_files=()):
    base = base or lab / 'Automation/Evidence/BinBridge637'
    normal = base / normal_dir
    plan, _ = validate_plan(normal, version)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    out = base / 'native' / stamp
    host = release.HOST
    native.idle(host)
    assert not (lab / 'Automation/stop-shipping-acceptance').exists()
    plugin = host / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    if not compile_editor:
        cook = editor_receipt or next(normal.glob('cook-*.log'))
        assert 'Link [x64] UnrealEditor-WayfarerRuntime.dll' in cook.read_text('utf-8', errors='replace')
        assert cook.stat().st_mtime >= plugin.stat().st_mtime >= (normal / 'acceptance-lock.json').stat().st_mtime
    out.mkdir(parents=True)
    release.OUT = out / 'stage'
    release.DEST = out / 'unused-package'
    evidence = host / 'Automation/Evidence'
    evidence.mkdir(exist_ok=True, parents=True)
    files = list((lab / 'SourceData').glob('*.json')) + list((lab / 'Automation/Fixtures').glob('*.json'))
    files += [lab / 'SourceData' / s for s in ('RuntimeWorld/ship.json', 'CargoLabels163/proposal-faces.json', 'SurfacePorts162/import-plan.json')]
    files.extend(extra_files)
    supplied = []
    report = evidence / 'client-integration-verification.json'
    # This commandlet also writes presentation-stability.json.
    reports = [evidence/name for name in ('client-integration-verification.json',
        'freight-risk317-verification.json','route-preview-verification.json',
        'transport-runtime-verification.json','interface226-verification.json',
        'stellar-art-interface-verification.json','stellar-client-verification.json',
        'presentation-stability.json')]
    backups = {p: p.read_bytes() for p in reports if p.exists()}
    pins = {k:lab/v for k,v in plan['options'].get('baseline_sources', {}).items()}
    with release.staged_inputs(version, isolated_sources=pins) as source:
        assert source == plan['sourceHashes']
        if compile_editor:
            from Build516 import benchmark as b
            from Workflow.resource_budget import check_ubt_trace_access
            args = [str(b.DOTNET),str(b.ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
                    'WayfarerCandidateEditor','Win64','Development','-Project='+str(host/'WayfarerCandidate.uproject'),
                    '-NoHotReload','-NoXGE','-NoUBA','-MaxParallelActions=8','-log='+str(out/'ubt.log')]
            check_ubt_trace_access(args)
            assert native.hidden(args,host,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1'),'editor-build',out)==0
        started = datetime.datetime.now().timestamp()
        try:
            for p in files:
                dest = host / p.relative_to(lab)
                if not dest.exists():
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copyfile(p, dest)
                    supplied.append((dest, release.sha(p)))
                assert release.sha(p) == release.sha(dest)
            args = [str(native.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(host/'WayfarerCandidate.uproject'),
                    '-run=WayfarerClientAudit','-UserDir='+str(out/'UserData'),*native.FLAGS]
            started = datetime.datetime.now().timestamp()
            code = native.hidden(args, host, dict(os.environ, WAYFARER_COMMANDLET='1'), 'full-client', out)
            assert report.exists() and report.stat().st_mtime >= started
            shutil.copyfile(report, out/'client-integration.json')
            result = release.read(report)
            assert result['personalSaveAccessed'] is False
            release.write(out/'result.json', dict(passed=code == 0 and result['passed'], exitCode=code,
                sourceHashes=source, editorModuleSHA=release.sha(plugin), reportSHA=release.sha(report),
                failed=[x['name'] for x in result['checks'] if not x['pass']], personalSaveAccessed=False))
        finally:
            for p in reports:
                if not p.exists(): continue
                if p.stat().st_mtime >= started:
                    shutil.copyfile(p, out/p.name)
                if p in backups:
                    if p.read_bytes() != backups[p]: p.write_bytes(backups[p])
                else:
                    p.unlink()
            for dest, identity in supplied:
                assert release.sha(dest) == identity
                dest.unlink()
    print(out/'result.json', flush=True)
    return code

if __name__ == '__main__':
    sys.exit(main())
