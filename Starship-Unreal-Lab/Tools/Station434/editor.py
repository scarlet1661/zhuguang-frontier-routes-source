"""Reuse the ordinary editor host; install only the accepted station additions."""
import ctypes
import os
import shutil
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
E = LAB / 'Automation/Evidence/Station434'
OUT = E / 'editor-r1'
sys.path.insert(0, str(LAB / 'Tools'))
sys.path.insert(0, str(LAB / 'Tools/World279'))
from Session370.capture import read, write, sha
from Workflow.resource_budget import reserve, check_ubt_trace_access
import native as runner


def build():
    ordinary = read(E / 'normal/static.json')
    assert read(E / 'normal/acceptance-verified.json')['passed']
    prior = LAB / 'Automation/Evidence/Sun431/editor/build-status.json'
    previous = read(prior)
    assert previous['exitCode'] == 0
    assert not (OUT / 'build-status.json').exists(), 'Reuse completed build'
    host = Path(previous['package'])
    runner.idle(host)
    source = Path('Plugins/WayfarerRuntime/Source')
    plugin = Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
    current = ordinary['sourceHashes']
    assert all(sha(LAB / source / n) == h for n, h in current.items())
    assert all(sha(host / source / n) == h for n, h in previous['sourceHashes'].items())
    assert set(previous['sourceHashes']) <= set(current), 'Unexpected removed source'
    assert sha(host / plugin) == sha(LAB / plugin) == previous['pluginSHA256']
    changed = {n for n, h in current.items() if previous['sourceHashes'].get(n) != h}
    OUT.mkdir(parents=True, exist_ok=True)
    backup = OUT / 'prior-431'
    backup.mkdir()
    live = LAB / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    live_hash = sha(live)
    binaries = {Path(n): h for n, h in previous['binaries'].items()}
    assert all(sha(host / n) == h for n, h in binaries.items())
    paths = [*(source / n for n in changed), *binaries]
    existed = {n: (host / n).exists() for n in paths}
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    with reserve('build', timeout=60, three_action_compile=True):
        for n in paths:
            if existed[n]:
                (backup / n).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(host / n, backup / n)
        success = False
        try:
            for n in changed:
                shutil.copy2(LAB / source / n, host / source / n)
            engine = runner.base.ENGINE
            args = [str(engine / 'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),
                    str(engine / 'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
                    'UnrealEditor', 'Win64', 'Development', '-Project=' + str(host / 'HostProject.uproject'),
                    '-Plugin=' + str(host / plugin), '-NoHotReload', '-NoUBA', '-NoXGE', '-NoUBTMakefiles',
                    '-MaxParallelActions=3', '-log=' + str(OUT / 'ubt.log')]
            code = runner.hidden(args, host, dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1'), 'compile', OUT)
            assert code == 0
            assert sha(live) == live_hash
            assert all(sha(host / source / n) == h for n, h in current.items())
            assert read(host / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules')['BuildId'] == read(engine / 'Binaries/Win64/UnrealEditor.modules')['BuildId']
            write(OUT / 'build-status.json', dict(task='BuildRuntime', state='completed', exitCode=0,
                package=str(host), sourceHashes=current, sourceScope='Ordinary current source; no native harness overrides',
                pluginSHA256=sha(LAB / plugin), binaries={str(n): sha(host / n) for n in binaries},
                ordinaryClientSHA256=read(E / 'normal/plan.json')['normalExecutableSHA'],
                priorBuild=str(prior), priorFiles=str(backup), noWindow=True, nullGraphics=True,
                installed=False, installedModuleUnchanged=True, personalSaveAccessed=False))
            success = True
        finally:
            if not success:
                for n in paths:
                    if existed[n]:
                        shutil.copy2(backup / n, host / n)
                    elif (host / n).exists():
                        assert (host / n).resolve().is_relative_to(host.resolve())
                        (host / n).unlink()
    files = []
    assets = read(E / 'assets/reload.json')['assets']
    asset_host = LAB / 'Automation/Work/Exterior427Assets'
    for n, h in assets.items():
        assert sha(asset_host / n) == h
        files.append(dict(source=str(asset_host / n), target=str(LAB / n), sha256=h, exists=False))
    assembly = E / 'assets/assembly.json'
    files.append(dict(source=str(assembly), target=str(LAB / 'Content/Station434/Data/assembly.json'), sha256=sha(assembly), exists=False))
    assert all(not Path(row['target']).exists() for row in files)
    config = LAB / 'Config/DefaultGame.ini'
    before = config.read_bytes()
    assert sha(config) == read(E / 'normal/acceptance-plan.json')['configHashes']['Config/DefaultGame.ini']
    assert b'StationInterior=' not in before and before.count(b'OuterRegionArt=True') == 1
    after = OUT / 'DefaultGame-after.ini'
    after.write_bytes(before.replace(b'OuterRegionArt=True', b'OuterRegionArt=True\r\nStationInterior=True'))
    write(OUT / 'installation-plan.json', dict(task='MAIN434', buildStatus=str(OUT / 'build-status.json'),
        sourceHashes=current, files=files, config=dict(target=str(config), beforeSHA256=sha(config), after=str(after), afterSHA256=sha(after)),
        requiredReleaseAcceptance=str(E / 'normal/acceptance-verified.json'), personalSaveAccessed=False))
    print('Ordinary editor ready; installed project unchanged.')


if __name__ == '__main__':
    build()
