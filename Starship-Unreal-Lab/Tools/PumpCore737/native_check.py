"""Run VerifyClient on the exact release source, in a private editor project."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

from client import LAB, OUT, SOURCE, game, observe_stop_request
from Workflow.resource_budget import check_ubt_trace_access, reserve

# This UE/MSVC toolchain decodes PCH output paths with the system ANSI codepage.
HOST = Path(tempfile.gettempdir()) / 'WayfarerC02Verify737'
REPORT = 'client-integration-verification.json'


def assets(source, dest):
    # Hard link read-only inputs. VerifyClient writes its reports, synthetic saves
    # and caches in this private project, never in Content or SourceData.
    for folder, directories, names in os.walk(source):
        directories[:] = [n for n in directories if n not in ('__pycache__', 'Developers', 'Collections')]
        local = dest / Path(folder).relative_to(source)
        local.mkdir(parents=True, exist_ok=True)
        for name in names:
            target = local / name
            original = Path(folder) / name
            if not target.exists():
                os.link(original, target)
            elif not target.samefile(original) and game.digest(target) != game.digest(original):
                raise ValueError(f'Unexpected verification input {target}')


def verify(baseline=False, *, release_dir=None):
    observe_stop_request()
    display=OUT.name=='LockerDisplay746'
    normal = OUT.parent/'ServiceHeader731/normal' if baseline else OUT/('normal-r1' if display else 'normal')
    if release_dir is not None:
        normal = release_dir
    expected = game.read(normal/'static.json')['sourceHashes']
    evidence = OUT/('native-731' if baseline else 'native-746' if OUT.name=='LockerDisplay746' else 'native-737')
    if release_dir is not None:
        evidence = normal.parent/'native'
    evidence.mkdir(exist_ok=True)
    for name in ('ubt.log','ubt.json','compile.log','compile-safety.json'):
        p = evidence/name
        if p.exists():
            p.rename(p.with_name(p.name+'.prior-'+str(p.stat().st_mtime_ns)))
    host = HOST
    host.mkdir(parents=True, exist_ok=True)
    game.guard.idle(host)
    if not (host/'WayfarerLab.uproject').exists():
        shutil.copy2(LAB/'逐光：边境航线.uproject', host/'WayfarerLab.uproject')
        shutil.copytree(LAB/'Config', host/'Config')
        plugin = Path('Plugins/WayfarerRuntime')
        (host/plugin).mkdir(parents=True)
        shutil.copy2(LAB/plugin/'WayfarerRuntime.uplugin', host/plugin/'WayfarerRuntime.uplugin')
        shutil.copytree(LAB/plugin/'Config', host/plugin/'Config')
    assets(LAB/'Content', host/'Content')
    assets(LAB/'SourceData', host/'SourceData')
    # MAIN737 preceded installation of the mesh. Later releases have the live
    # cartridge in Content, including the subsequently approved replacements.
    if not baseline and not display and release_dir is None:
        assets(LAB/'Automation/Work/Release382Assets/Content/Wayfarer/PumpCore737',
               host/'Content/Wayfarer/PumpCore737')
    pin = game.read(OUT.parent/'RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    base = game.read(OUT.parent/'ServiceHeader731/normal/static.json')['sourceHashes']
    private = host / SOURCE.relative_to(LAB)
    for part, sha in expected.items():
        src = SOURCE/part
        if game.digest(src) != sha:
            if part in pin and (LAB/pin[part]).exists() and game.digest(LAB/pin[part]) == sha:
                src = LAB/pin[part]
            else:
                # Shipping build guard preserves every replaced host input.
                options = [p for p in (OUT/'shipping-build').rglob(Path(part).name)
                           if p.is_file() and game.digest(p) == sha]
                if not options:
                    raise ValueError(f'Missing verified source {part} ({sha})')
                src = options[0]
        assert game.digest(src) == sha
        target = private/part
        if not target.exists() or game.digest(target) != sha:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src,target)
    for target in private.rglob('*'):
        if target.is_file() and target.relative_to(private).as_posix() not in expected:
            assert baseline and target.relative_to(private).as_posix() not in base
            target.unlink()
    reports = host/'Automation/Evidence'
    reports.mkdir(parents=True, exist_ok=True)
    previous = reports/REPORT
    if previous.exists():
        previous.rename(reports/(REPORT+'.prior-'+str(previous.stat().st_mtime_ns)))
    engine = game.engine.parents[1]
    exe = engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'
    ubt = engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'
    check_ubt_trace_access([str(ubt)])
    env = dict(os.environ, WAYFARER_COMMANDLET='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    project = host/'WayfarerLab.uproject'
    with reserve('build', three_action_compile=True):
        game.run_tool([str(exe),str(ubt),'UnrealEditor','Win64','Development','-Project='+str(project),
                       '-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3',
                       '-log='+str(evidence/'ubt.log')],host,'compile',evidence,env)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),evidence/'authorization.json',0)
    code = game.guard.hidden([str(game.engine/'UnrealEditor-Cmd.exe'),str(project),
                              '-run=WayfarerClientAudit',*game.guard.FLAGS],
                             host,env,'verify-client',evidence)
    for data in reports.glob('*.json'):
        shutil.copyfile(data,evidence/data.name)
    raw = game.read(evidence/REPORT) if (evidence/REPORT).exists() else {}
    game.write(evidence/'result.json',dict(passed=code==0 and raw.get('passed') is True,
        exitCode=code, sourceHashes=expected, report=str(evidence/REPORT),
        failedChecks=[r['name'] for r in raw.get('checks',[]) if not r['pass']],
        personalSaveAccessed=False))
    print('VerifyClient',code,'failed checks',len([c for c in raw.get('checks',[]) if not c['pass']]),flush=True)
    return code


if __name__=='__main__':
    if '--locker-display' in sys.argv:
        OUT=OUT.parent/'LockerDisplay746'
        HOST=Path(tempfile.gettempdir())/'WayfarerC02Verify746'
    sys.exit(verify('--baseline' in sys.argv))
