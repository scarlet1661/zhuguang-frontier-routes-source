"""Stage the approved reference windshield against the archived MAIN830 native materials."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from contextlib import ExitStack

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools/Exterior748'))
from outlet827_stage import background_scope, exterior, game, use_host_shell

OUT = LAB / 'Automation/Evidence/K01Windshield831'
PREVIOUS = LAB / 'Automation/Evidence/K01ShellMatch830/assets/539f2259009c'
PREVIOUS_SCOPE = '/Game/K01ShellMatch830/'
SCOPE = '/Game/K01Windshield831'
NAME = 'SM_K01_ForwardShell829'
ASSET = f'{SCOPE}/Meshes/{NAME}'
PARENT = '/Game/Wayfarer/Materials/M_Industrial'
PAINT = {
    'MI_K01_PressFrame': {'tint': [.20, .158, .127], 'roughness': .52, 'metallic': .27},
    'MI_K01_WindowSeal': {'tint': [.029, .023, .021], 'roughness': .78, 'metallic': 0.},
}


def stage():
    manifest = game.read(HERE / 'model/manifest.json')
    assert set(manifest['parts']) == {NAME}
    row = manifest['parts'][NAME]
    fbx = (HERE / 'model' / row['fbx']).resolve(strict=True)
    assert fbx.is_relative_to(HERE / 'model') and game.digest(fbx) == row['sha256']
    slots = set(row['slotAssets'].values())
    shared = {p for p in slots if p.startswith('/Game/Wayfarer/')} | {PARENT}
    previous = {p for p in slots if p.startswith(PREVIOUS_SCOPE)}
    palette = {f'{SCOPE}/Materials/{name}': recipe for name, recipe in PAINT.items()
               if f'{SCOPE}/Materials/{name}' in slots}
    assert slots <= shared | previous | palette.keys()
    old = game.read(PREVIOUS / 'reopen.json')[NAME]
    assert previous <= set(old['bindings'].values()), 'Unknown MAIN830 donor'
    donor_sources = {p: PREVIOUS / 'native' / (p.removeprefix(PREVIOUS_SCOPE) + '.uasset') for p in previous}
    recipe = dict(fbx=str(fbx), model=row, asset=ASSET, parent=PARENT, palette=palette,
                  nativeCommandlet=game.digest(HERE / 'native.py'),
                  donors={p:game.digest(path) for p,path in donor_sources.items()})
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:12]
    dest = OUT / 'assets' / key
    dest.mkdir(parents=True, exist_ok=True)
    game.write(dest / 'recipe.json', recipe)
    package = dest / 'bundle/files.json'
    if package.is_file():
        assert game.read(dest / 'import.json') == game.read(dest / 'reopen.json')
        assert all(game.digest(package.parent / n) == sha for n,sha in game.read(package).items())
        return dest

    deps = exterior.dependencies({p:p for p in shared})
    assert all(exterior.relative(p) in deps for p in shared)
    content = game.host / 'Content'
    candidate = content / 'K01Windshield831'
    old_root = content / 'K01ShellMatch830'
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    assert not candidate.exists() and not old_root.exists(), 'Isolated asset mount is already in use'
    exterior.OUT = dest
    with exterior.stage(deps), ExitStack() as cleanup:
        old_root.mkdir()
        cleanup.callback(old_root.rmdir)
        (old_root / 'Materials').mkdir()
        cleanup.callback((old_root / 'Materials').rmdir)
        for asset, path in donor_sources.items():
            mounted = game.host / exterior.relative(asset)
            shutil.copy2(path, mounted)
            cleanup.callback(mounted.unlink)
        try:
            for phase in ('import', 'reopen'):
                args = [str(game.engine / 'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                        '-script=' + str(HERE / 'native.py'), *game.guard.FLAGS]
                env = dict(os.environ, WF_WINDSHIELD831=str(dest), WF_EXTERIOR_LAB=str(LAB), WF_EXTERIOR_PHASE=phase,
                           WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
                with exterior.reserve('texture'):
                    game.run_tool(args, game.host, phase, dest, env)
                assert (dest / (phase + '.json')).is_file()
            assert game.read(dest / 'import.json') == game.read(dest / 'reopen.json')
            game.write(dest / 'asset.json', dict(asset=ASSET, cookSinglePackageNoRefs=True))
            game.bundle(dest, Path(ASSET[6:]), 'K01Windshield831_' + key, assets_only=True,
                        extra_assets=sorted(palette), container_name='zzzzK01Windshield831_P')
        finally:
            if candidate.exists():
                archived = dest / 'native'
                if archived.exists():
                    archived = dest / f'native-{os.getpid()}'
                candidate.rename(archived)
    return dest


if __name__ == '__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    use_host_shell()
    OUT.mkdir(parents=True, exist_ok=True)
    with background_scope(OUT, task='K01 reference windshield isolated import'):
        print(stage(), flush=True)
