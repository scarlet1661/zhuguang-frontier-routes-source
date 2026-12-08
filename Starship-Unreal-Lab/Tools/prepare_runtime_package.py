"""Create an isolated ASCII packaging host. Never give UAT persistent source/log folders."""
import argparse
import datetime
import hashlib
import json
import shutil
import tempfile
import uuid
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
E = LAB / 'Automation/Evidence'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(configuration='Shipping', compiled_receipt=None):
    assert configuration in ('Shipping', 'Development')
    candidate = read(E / 'runtime-candidate.json')
    if compiled_receipt is not None:
        # MAIN213: package a tested isolated module before touching a user's
        # installed DLL. Only this fixed, CPU-verified task is accepted.
        receipt = Path(compiled_receipt).resolve()
        ui226 = receipt.is_relative_to(E / 'Interface226-20261029')
        desktop259 = receipt == E / 'FlightPilot256-20261030/runtime-20261030-234249-3987b6d2/build-status.json'
        assert (desktop259 or ui226 or receipt.is_relative_to(E / 'EngineerRuntime-20261028')) and receipt.name == 'build-status.json'
        run = read(receipt.parent / 'status.json')
        assert run['task'] == ('MAIN256' if desktop259 else 'MAIN226' if ui226 else 'MAIN213') and run['passed'] and run['productionUnchanged'] and run['pid'] is None
        if ui226:
            for name in ('interface225-verification.json','interface226-verification.json'):
                assert read(receipt.parent/name)['passed']
        candidate = {'buildStatus': receipt.relative_to(LAB).as_posix()}
    status = read(LAB / candidate['buildStatus'])
    assert status['exitCode'] == 0 and status['state'] == 'completed'
    compiled = Path(status['package']) / 'Plugins/WayfarerRuntime'
    plugin = LAB / 'Plugins/WayfarerRuntime'
    for source in (plugin / 'Source').rglob('*'):
        if source.is_file():
            assert sha(source) == sha(compiled / source.relative_to(plugin)), source.name
    if compiled_receipt is None:
        assert sha(plugin / 'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll').upper() == candidate['dllHash'].upper()
    else:
        identity = read(receipt.parent / 'module-identity.json')
        assert sha(compiled / 'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll') == identity['sha256']
        assert read(receipt.parent / 'client-integration-verification.json')['passed']
        assert read(receipt.parent / 'engineer-runtime-verification.json')['passed']
    client = read(E / 'client-integration-verification.json')
    assert client['passed'] and client['clientActorFromMap']
    assert read(E / 'cabin-presentation-verification.json')['passed']
    root = Path(tempfile.gettempdir()) / 'WayfarerPackaging'
    host = root / (datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8])
    assert str(host).isascii() and not host.exists()
    host.mkdir(parents=True)
    fingerprints = {}
    for source in (LAB / 'Content').rglob('*'):
        if source.is_file() and source.suffix in ('.uasset', '.umap'):
            relative = source.relative_to(LAB)
            target = host / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            assert sha(source) == sha(target)
            fingerprints[relative.as_posix()] = sha(source)
    ui_assets = {}
    if compiled_receipt is not None and ui226:
        ui_assets = read(receipt.parent/'ui-assets.json'); assert len(ui_assets)==7
        for rel,digest in ui_assets.items():
            assert rel.startswith('Content/Wayfarer/Runtime/Interface225/') and sha(Path(status['package'])/rel)==digest
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(Path(status['package'])/rel,dst)
    staged = host / 'Plugins/WayfarerRuntime'
    staged.mkdir(parents=True)
    for name in ('Source', 'Binaries'):
        shutil.copytree((compiled if compiled_receipt is not None else plugin) / name, staged / name)
    shutil.copy2(plugin / 'WayfarerRuntime.uplugin', staged)
    project = {'FileVersion': 3, 'EngineAssociation': '5.8', 'Plugins': [
        {'Name': 'WayfarerRuntime', 'Enabled': True},
        {'Name': 'PythonScriptPlugin', 'Enabled': False},
        {'Name': 'EditorScriptingUtilities', 'Enabled': False},
        {'Name': 'UdpMessaging', 'Enabled': False},
        {'Name': 'TcpMessaging', 'Enabled': False},
        {'Name': 'TraceUtilities', 'Enabled': False}]}
    (host / 'WayfarerCandidate.uproject').write_text(json.dumps(project, indent=2), encoding='utf-8')
    config = host / 'Config'
    config.mkdir()
    # Only graphics/Windows/map settings: no editor Python startup, mobile file server or keys.
    sections = {'[/Script/EngineSettings.GameMapsSettings]', '[/Script/Engine.RendererSettings]',
                '[/Script/WindowsTargetPlatform.WindowsTargetSettings]'}
    output = []
    keep = False
    for line in (LAB / 'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('['):
            keep = line.strip() in sections
        if keep:
            if line.startswith(('EditorStartupMap=', 'GameDefaultMap=')):
                line = line.split('=')[0] + '=/Game/Wayfarer/Maps/WayfarerPlay'
            output.append(line)
    (config / 'DefaultEngine.ini').write_text('\n'.join(output) + '\n', encoding='utf-8')
    # MAIN206: carry the reviewed MAIN205 local-shadow filter into new packages.
    # Do not copy arbitrary editor or user SystemSettings entries.
    shadow_filter = []
    in_system = False
    for line in (LAB / 'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('['): in_system = line.strip() == '[SystemSettings]'
        if in_system and line.strip().startswith('r.Shadow.Virtual.SMRT.TexelDitherScaleLocal='):
            shadow_filter.append(line.strip())
    assert shadow_filter == ['r.Shadow.Virtual.SMRT.TexelDitherScaleLocal=12'], 'Reviewed MAIN205 filter changed; re-evaluate before packaging'
    with (config / 'DefaultEngine.ini').open('a', encoding='utf-8') as stream:
        stream.write('\n[SystemSettings]\n' + shadow_filter[0] + '\n')
    shutil.copy2(LAB / 'Config/DefaultInput.ini', config)
    # Carry the authored brightness profile into packaged GGameIni, too. Do not
    # copy arbitrary sections or generated/user settings from the editor.
    lighting = []
    in_lighting = False
    for line in (LAB / 'Config/DefaultGame.ini').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('['):
            in_lighting = line.strip() == '[WayfarerLighting]'
        if in_lighting:
            lighting.append(line)
    assert lighting, 'Missing reviewed runtime lighting profile'
    (config / 'DefaultGame.ini').write_text('''[/Script/EngineSettings.GeneralProjectSettings]
ProjectID=9FBC1D6B49A042BE8613348E8203384E
ProjectName=Wayfarer Unreal Candidate
[/Script/UnrealEd.ProjectPackagingSettings]
BuildConfiguration=PPBC_CONFIGURATION
IncludePrerequisites=False
IncludeCrashReporter=False
UsePakFile=True
bUseIoStore=True
bUseZenStore=False
bSkipEditorContent=True
+MapsToCook=(FilePath="/Game/Wayfarer/Maps/WayfarerPlay")
+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Runtime")
+DirectoriesToAlwaysCook=(Path="/Game/Engineer216")
'''.replace('PPBC_CONFIGURATION', 'PPBC_' + configuration) + '\n'.join(lighting) + '\n', encoding='utf-8')
    (host / 'package-source-manifest.json').write_text(json.dumps(fingerprints, indent=2), encoding='utf-8')
    # These directories are disposable and owned by this one UAT invocation.
    for name in ('UATLogs', 'FinalLogs', 'Package'):
        (host / name).mkdir()
    plan = {'task': 'MAIN-131-package', 'host': str(host), 'project': str(host / 'WayfarerCandidate.uproject'),
            'configuration': configuration, 'isolatedCompiledOnly': compiled_receipt is not None,
            'networkDiagnostics': 'Shipping disables engine Trace TCP control; network messaging plugins explicitly disabled',
            'assetCount': len(fingerprints), 'buildStatus': candidate['buildStatus'],
            'clientReportHash': sha(E / 'client-integration-verification.json'),
            'cabinReportHash': sha(E / 'cabin-presentation-verification.json'),
            'unityReadOnly': True, 'personalSaveAccessed': False, 'desktopChanged': False}
    if ui_assets:plan.update(task='MAIN226-interface-package',uiAssets=ui_assets)
    if compiled_receipt is not None and desktop259:
        from Release259 import prepare_plan
        prepare_plan(plan, host, receipt)
    (E / ('runtime-package-plan-' + host.name + '.json')).write_text(json.dumps(plan, indent=2), encoding='utf-8')
    (E / 'runtime-package-plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print(json.dumps({'prepared': str(host), 'assets': len(fingerprints)}))

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--configuration', choices=('Shipping', 'Development'), default='Shipping')
    prepare(parser.parse_args().configuration)
