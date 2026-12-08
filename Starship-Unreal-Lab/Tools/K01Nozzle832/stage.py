"""Import the two ring visuals and cumulative hull in the isolated MAIN831 asset host."""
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

OUT = LAB / 'Automation/Evidence/K01Nozzle832'
OLDER = LAB / 'Automation/Evidence/K01ShellMatch830/assets/539f2259009c'
PREVIOUS = '/Game/K01ShellMatch830'
SCOPE = '/Game/K01Nozzle832'
NAMES = ('part_02475', 'part_02476', 'part_02484')
PARENT = '/Game/Wayfarer/Materials/M_Industrial'
PALETTE = {
    SCOPE + '/Materials/MI_K01_NozzleSilver': dict(tint=[.62, .65, .67], roughness=.32, metallic=.76),
    SCOPE + '/Materials/MI_K01_NozzleRubber': dict(tint=[.023, .026, .029], roughness=.52, metallic=0.),
}
CONTAINER = 'zzzzK01Nozzle832_P'
FIRST = OUT / 'assets/dee2312cbc9e'
HEAT = '/Game/Wayfarer/Materials/Instances/MI_mat_0244'


def prepare():
    model = HERE / 'model'
    rows = game.read(model / 'manifest.json')['parts']
    assert set(rows) == set(NAMES)
    sources = {p['id']: p for p in game.read(LAB / 'SourceData/import-manifest.json')['parts']
               if p['id'] in NAMES}
    for name, row in rows.items():
        fbx = (model / row['fbx']).resolve(strict=True)
        assert fbx.is_relative_to(model) and game.digest(fbx) == row['sha256']
        row['fbx'] = str(fbx)
        row['asset'] = SCOPE + '/Meshes/' + name
        pivot = row['pivotCm'] if 'pivotCm' in row else row['pivot']
        assert len(pivot) == 3 and max(abs(a-b) for a,b in zip(sources[name]['origin'], pivot)) < .01, name
        row['sourcePivotCm'] = sources[name]['origin']
        assert len(row['orientationWitnessesLocalCm']) >= 1, name
    old = game.read(OLDER / 'reopen.json')['part_02484']['bindings']
    assert all(rows['part_02484']['slotAssets'].get(s) == p for s,p in old.items())
    mats = {p for row in rows.values() for p in row['slotAssets'].values()}
    assert PALETTE.keys() <= mats
    private = {p for p in mats if p.startswith(PREVIOUS + '/Materials/')}
    shared = mats - private - PALETTE.keys() | {PARENT}
    # The hull retains both markings. Mount their old native textures and parents for import/cook.
    atlases = game.read(OLDER / 'coatings.json')['atlases']
    textures = {}
    for name, atlas in atlases.items():
        material = PREVIOUS + '/Materials/MI_K01_' + name
        if material in private:
            path = PREVIOUS + '/Textures/T_K01_' + name + '_BC'
            private.add(path)
            shared.update((atlas['donor'], atlas['orm']))
            textures[material] = dict(baseColor=path, orm=atlas['orm'], parent=atlas['donor'])
    assert all(p.startswith('/Game/') for p in shared)
    donors = {p: OLDER / 'native' / (p.removeprefix(PREVIOUS + '/') + '.uasset') for p in private}
    deps = exterior.dependencies({p:p for p in shared})
    assert all(exterior.relative(p) in deps for p in shared), shared
    recipe = dict(rows=rows, palette=PALETTE, parent=PARENT, atlases=textures,
                  importer=game.digest(HERE / 'native.py'),
                  donors={p:game.digest(file) for p,file in donors.items()},
                  dependencies={r.as_posix():game.digest(f) for r,f in deps.items()})
    if HEAT in mats:
        for name in NAMES[:2]:
            assert rows[name]['slotAssets']['K01_HeatLip'] == HEAT
        first = game.read(FIRST / 'recipe.json')
        hull = rows['part_02484']
        assert PALETTE == first['palette']
        unchanged = list(PALETTE)
        if hull['sha256'] == first['rows']['part_02484']['sha256']:
            unchanged.append(hull['asset'])
        recipe['reusedNative'] = {path:game.digest(FIRST / 'native' / (path.removeprefix(SCOPE+'/')+'.uasset'))
                                  for path in unchanged}
    return recipe, donors, deps


def verify_bundle(dest, paths):
    bundle = dest / 'bundle'
    files = game.read(bundle / 'files.json')
    assert set(files) == {CONTAINER + suffix for suffix in ('.pak', '.utoc', '.ucas')}
    assert all(game.digest(bundle / n) == h for n,h in files.items())
    cooked = {line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.', 1)[0]
              for line in (bundle / 'io.txt').read_text('utf8').splitlines()}
    assert cooked == {p.removeprefix('/Game/') for p in paths}
    assert game.read(dest / 'reopen.json') == game.read(dest / 'import.json')


def stage():
    recipe, donors, deps = prepare()
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:12]
    dest = OUT / 'assets' / key
    dest.mkdir(parents=True, exist_ok=True)
    paths = [recipe['rows'][n]['asset'] for n in NAMES] + sorted(PALETTE)
    # Isolate this revision while the artist continues iterating on the editable FBX files.
    inputs = dest / 'input'
    inputs.mkdir(exist_ok=True)
    for row in recipe['rows'].values():
        source = Path(row['fbx'])
        fixed = inputs / source.name
        if not fixed.is_file():
            shutil.copy2(source, fixed)
        assert game.digest(fixed) == row['sha256'], f'FBX changed while staging {source.name}'
        row['fbx'] = str(fixed)
    game.write(dest / 'recipe.json', recipe)
    if (dest / 'bundle/files.json').is_file():
        verify_bundle(dest, paths)
        return dest

    content = game.host / 'Content'
    old = content / 'K01ShellMatch830'
    current = content / 'K01Nozzle832'
    exterior.OUT = dest
    exterior.observe_stop_request()
    # Hold the project-wide heavy-work mutex across all temporary mounts and phases.
    with exterior.reserve('cook'):
        game.guard.idle(game.host)
        assert not old.exists() and not current.exists(), 'Isolated project already has a private mount'
        with exterior.stage(deps), ExitStack() as cleanup:
            old.mkdir()
            cleanup.callback(old.rmdir)
            for dirname in sorted({exterior.relative(p).parent.name for p in donors}):
                folder = old / dirname
                folder.mkdir()
                cleanup.callback(folder.rmdir)
            for asset, src in donors.items():
                target = game.host / exterior.relative(asset)
                assert target.is_relative_to(old)
                shutil.copy2(src, target)
                cleanup.callback(target.unlink)
            try:
                for asset, sha in recipe.get('reusedNative', {}).items():
                    rel = Path(asset.removeprefix(SCOPE+'/') + '.uasset')
                    source = FIRST / 'native' / rel
                    target = current / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
                    assert game.digest(target) == sha
                for phase in ('import', 'reopen'):
                    exterior.observe_stop_request()
                    args = [str(game.engine / 'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                            '-script=' + str(HERE / 'native.py'), *game.guard.FLAGS]
                    env = dict(os.environ, WF_K01_NOZZLE832=str(dest), WF_EXTERIOR_LAB=str(LAB),
                               WF_EXTERIOR_PHASE=phase, WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
                    game.run_tool(args, game.host, phase, dest, env)
                    assert (dest / (phase + '.json')).is_file(), dest / (phase + '.log')
                assert game.read(dest / 'import.json') == game.read(dest / 'reopen.json')
                for asset, sha in recipe.get('reusedNative', {}).items():
                    assert game.digest(game.host / exterior.relative(asset)) == sha
                game.write(dest / 'asset.json', dict(asset=paths[0], cookSinglePackageNoRefs=True))
                game.bundle(dest, Path(paths[0][6:]), 'K01Nozzle832_' + key, assets_only=True,
                            extra_assets=paths[1:], container_name=CONTAINER)
                verify_bundle(dest, paths)
            finally:
                if current.exists():
                    archive = dest / ('native' if (dest / 'bundle/files.json').is_file() else f'partial-{os.getpid()}')
                    assert not archive.exists()
                    current.rename(archive)
    return dest


if __name__ == '__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    use_host_shell()
    OUT.mkdir(exist_ok=True)
    with background_scope(OUT / 'assets', task='K01 isolated nozzle import, reopen and cook'):
        print(stage(), flush=True)
