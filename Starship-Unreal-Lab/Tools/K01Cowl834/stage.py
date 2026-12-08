"""Import, reopen and cook the repaired aft-cowl meshes against the MAIN833 installed finishes."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools/Exterior748'))
from outlet827_stage import background_scope, exterior, game, use_host_shell

OUT = LAB / 'Automation/Evidence/K01Cowl834'
BASE830 = LAB / 'Automation/Evidence/K01ShellMatch830/assets/539f2259009c'
BASE832 = LAB / 'Automation/Evidence/K01Nozzle832/assets/c7eba00c0a80'
BASE833 = LAB / 'Automation/Evidence/K01Cowl833/assets/3b53afa9fb52'
SCOPE = '/Game/K01Cowl834'
CONTAINER = 'zzzzK01Cowl834_P'
PARENT = '/Game/Wayfarer/Materials/M_Industrial'
NAMES = {'part_02478', 'part_02479', 'part_02484'}
FIRST = OUT / 'assets/88287efc82a7'
HULL = 'part_02484'
PATCH = 'zzzzK01Cowl834_1_P'


def prepare():
    model = HERE / 'model'
    rows = game.read(model / 'manifest.json')['parts']
    assert rows and rows.keys() <= NAMES
    base_rows = game.read(BASE833 / 'reopen.json')
    source_parts = {p['id']: p for p in game.read(LAB / 'SourceData/import-manifest.json')['parts']
                    if p['id'] in rows}
    assert rows and set(source_parts) == set(rows)
    for name, row in rows.items():
        fbx = (model / row['fbx']).resolve(strict=True)
        assert fbx.is_relative_to(model) and game.digest(fbx) == row['sha256']
        row['fbx'] = str(fbx)
        assert row['asset'] == SCOPE + '/Meshes/' + name
        pivot = source_parts[name]['origin']
        assert len(row['pivotCm']) == 3 and max(abs(a-b) for a,b in zip(row['pivotCm'], pivot)) < .01
        row['sourcePivotCm'] = pivot
        assert row['orientationWitnessesLocalCm']
        for slot, material in base_rows[name]['bindings'].items():
            assert row['slotAssets'].get(slot) == material, (name, slot, material)
    paths = {p for row in rows.values() for p in row['slotAssets'].values()}
    shared = {PARENT}
    donors = {}
    atlases = {}
    mounted_roots = {'K01ShellMatch830':BASE830, 'K01Nozzle832':BASE832, 'K01Cowl833':BASE833}
    coatings = game.read(BASE830 / 'coatings.json')['atlases']
    for path in sorted(paths):
        parts = Path(path.removeprefix('/Game/')).parts
        assert path.startswith('/Game/') and '..' not in parts
        if parts[0] not in mounted_roots:
            shared.add(path)
            continue
        base = mounted_roots[parts[0]]
        donors[path] = (base / 'native' / Path(*parts[1:])).with_suffix('.uasset')
        atlas = coatings.get(parts[-1].removeprefix('MI_K01_'))
        if atlas and base == BASE830:
            name = parts[-1].removeprefix('MI_K01_')
            tex = 'T_K01_' + name + '_BC'
            bc = '/Game/K01ShellMatch830/Textures/' + tex
            donors[bc] = BASE830 / 'native/Textures' / (tex + '.uasset')
            shared.update((atlas['donor'], atlas['orm']))
            atlases[path] = dict(baseColor=bc, orm=atlas['orm'], parent=atlas['donor'])
    deps = exterior.dependencies({p:p for p in shared})
    assert all(exterior.relative(p) in deps for p in shared), shared
    recipe = dict(rows=rows, atlases=atlases, importer=game.digest(HERE / 'native.py'),
                  donors={p:game.digest(f) for p,f in donors.items()},
                  dependencies={r.as_posix():game.digest(f) for r,f in deps.items()})
    if (FIRST / 'bundle/files.json').is_file():
        first = game.read(FIRST / 'recipe.json')['rows']
        if rows[HULL]['sha256'] != first[HULL]['sha256']:
            for key in NAMES - {HULL}:
                assert rows[key]['sha256'] == first[key]['sha256']
                assert rows[key]['slotAssets'] == first[key]['slotAssets']
            recipe['inheritedFrom'] = dict(path=str(FIRST),
                        reopenSHA256=game.digest(FIRST / 'reopen.json'),
                        bundleSHA256=game.digest(FIRST / 'bundle/files.json'))
    return recipe, donors, deps


def verify(dest, paths, inherited):
    bundle = dest / 'bundle'
    files = game.read(bundle / 'files.json')
    expected_files = {CONTAINER+s for s in ('.pak','.ucas','.utoc')}
    if inherited:
        expected_files |= {PATCH+s for s in ('.pak','.ucas','.utoc')}
    assert set(files) == expected_files
    assert all(game.digest(bundle / n) == h for n,h in files.items())
    cooked = {line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
              for line in (bundle / 'io.txt').read_text('utf8').splitlines()}
    assert cooked == {p.removeprefix('/Game/') for p in paths}
    assert game.read(dest / 'reopen.json') == game.read(dest / 'import.json')


def include_original_container(bundle):
    files = game.read(bundle / 'files.json')
    for name, digest in game.read(FIRST / 'bundle/files.json').items():
        original = FIRST / 'bundle' / name
        local = bundle / name
        assert game.digest(original) == digest
        if not local.exists():
            os.link(original, local)
        assert game.digest(local) == digest
        files[name] = digest
    game.write(bundle / 'files.json', files)


def stage():
    recipe, donors, deps = prepare()
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:12]
    dest = OUT / 'assets' / key
    inputs = dest / 'input'
    inputs.mkdir(parents=True, exist_ok=True)
    for row in recipe['rows'].values():
        source = Path(row['fbx'])
        pinned = inputs / source.name
        if not pinned.exists():
            shutil.copy2(source, pinned)
        assert game.digest(pinned) == row['sha256'], source
        row['fbx'] = str(pinned)
    inherited = recipe.get('inheritedFrom')
    changed = {HULL:recipe['rows'][HULL]} if inherited else recipe['rows']
    paths = [r['asset'] for r in changed.values()]
    game.write(dest / 'recipe.json', recipe)
    if (dest / 'bundle/files.json').is_file():
        if inherited:
            include_original_container(dest / 'bundle')
        verify(dest, paths, inherited)
        return dest
    current = game.host / 'Content/K01Cowl834'
    exterior.OUT = dest
    exterior.observe_stop_request()
    with exterior.reserve('cook'):
        game.guard.idle(game.host)
        assert not current.exists(), current
        with exterior.stage(deps), ExitStack() as cleanup:
            folders = sorted({(game.host / exterior.relative(p)).parent for p in donors})
            for root in sorted({f.parent for f in folders}):
                assert not root.exists(), root
                root.mkdir()
                cleanup.callback(root.rmdir)
            for folder in folders:
                folder.mkdir()
                cleanup.callback(folder.rmdir)
            for asset, src in donors.items():
                target = game.host / exterior.relative(asset)
                shutil.copy2(src, target)
                cleanup.callback(target.unlink)
            try:
                for phase in ('import', 'reopen'):
                    exterior.observe_stop_request()
                    args = [str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                            '-script=' + str(HERE/'native.py'), *game.guard.FLAGS]
                    env = dict(os.environ, WF_K01_COWL834=str(dest), WF_EXTERIOR_LAB=str(LAB),
                               WF_EXTERIOR_PHASE=phase, WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
                    game.run_tool(args, game.host, phase, dest, env)
                    assert (dest / (phase + '.json')).is_file(), dest / (phase + '.log')
                assert game.read(dest / 'import.json') == game.read(dest / 'reopen.json')
                if inherited:
                    for phase in ('import', 'reopen'):
                        receipt = dest / (phase + '.json')
                        delta = game.read(receipt)
                        assert set(delta) == {HULL}
                        game.write(dest / (phase + '-changed.json'), delta)
                        prior = game.read(FIRST / (phase + '.json'))
                        game.write(receipt, {**prior, **delta})
                game.write(dest / 'asset.json', dict(asset=paths[0], cookSinglePackageNoRefs=True))
                game.bundle(dest, Path(paths[0][6:]), 'K01Cowl834_' + key, assets_only=True,
                            extra_assets=paths[1:], container_name=PATCH if inherited else CONTAINER)
                if inherited:
                    include_original_container(dest / 'bundle')
                verify(dest, paths, inherited)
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
    with background_scope(OUT / 'assets', task='K01 repaired aft joint private mesh import, reopen and cook'):
        print(stage(), flush=True)
