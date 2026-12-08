"""Import and cook the MAIN835 private meshes over the selected MAIN834 client."""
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

EVIDENCE = LAB / 'Automation/Evidence'
OUT = EVIDENCE / 'K01Cowl835'
BASE = EVIDENCE / 'K01Cowl834/assets/1b938bf40934'
CONTAINER = 'zzzzK01Cowl835_2_P'


def inputs():
    baseline = game.read(BASE / 'recipe.json')
    rows = game.read(HERE / 'model/manifest.json')['parts']
    assert rows.keys() == baseline['rows'].keys()
    for part, row in rows.items():
        old = baseline['rows'][part]
        for field in ('asset', 'uvChannels', 'slotAssets'):
            assert row[field] == old[field], (part, field)
        assert max(abs(a-b) for a, b in zip(old['sourcePivotCm'], row['pivotCm'], strict=True)) < .01
        row['sourcePivotCm'] = old['sourcePivotCm']
        src = (HERE / 'model' / row['fbx']).resolve(strict=True)
        assert src.parent == HERE / 'model' and game.digest(src) == row['sha256']
        assert row['sha256'] != old['sha256']
        row['fbx'] = str(src)

    sources = {'K01ShellMatch830': 'K01ShellMatch830/assets/539f2259009c',
               'K01Cowl833': 'K01Cowl833/assets/3b53afa9fb52'}
    donors = {}
    for asset, sha in baseline['donors'].items():
        owner, local = asset.removeprefix('/Game/').split('/', 1)
        donor = EVIDENCE / sources[owner] / 'native' / (local + '.uasset')
        assert game.digest(donor) == sha, donor
        donors[asset] = donor
    deps = {Path(rel): LAB / rel for rel in baseline['dependencies']}
    assert all(game.digest(src) == baseline['dependencies'][rel.as_posix()] for rel, src in deps.items())
    recipe = dict(rows=rows, atlases=baseline['atlases'], importer=game.digest(HERE / 'native.py'),
                 baselineRecipeSHA256=game.digest(BASE / 'recipe.json'), container=CONTAINER)
    return recipe, donors, deps


def verify(dest):
    native = game.read(dest / 'reopen.json')
    assert native == game.read(dest / 'import.json')
    bundle = dest / 'bundle'
    files = game.read(bundle / 'files.json')
    assert set(files) == {CONTAINER + s for s in ('.pak', '.ucas', '.utoc')}
    assert all(game.digest(bundle / name) == sha for name, sha in files.items())
    cooked = {line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.', 1)[0]
              for line in (bundle / 'io.txt').read_text('utf8').splitlines()}
    assert cooked == {r['asset'].removeprefix('/Game/') for r in native.values()}
    rows = game.read(dest / 'recipe.json')['rows']
    old = game.read(BASE / 'reopen.json')
    game.write(dest / 'overlay.json', dict(baseMounted=str(BASE / 'mounted'),
        baseMountedSHA256=game.digest(BASE / 'mounted/files.json'), mountedOver=['zzzzK01Cowl834_P', 'zzzzK01Cowl834_1_P'],
        container=CONTAINER, bundleSHA256=game.digest(bundle / 'files.json'), receiptSHA256=game.digest(dest / 'reopen.json'),
        parts={p: dict(fbxSHA256=rows[p]['sha256'], asset=v['asset'], originalTriangles=old[p]['triangles'],
                       nativeTriangles=v['triangles'], bindings=v['bindings']) for p, v in native.items()}))


def stage():
    recipe, donors, deps = inputs()
    key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:12]
    dest = OUT / 'assets' / key
    pinned = dest / 'input'
    pinned.mkdir(parents=True, exist_ok=True)
    for row in recipe['rows'].values():
        path = Path(row['fbx'])
        target = pinned / path.name
        if not target.exists():
            shutil.copy2(path, target)
        assert game.digest(target) == row['sha256']
        row['fbx'] = str(target)
    game.write(dest / 'recipe.json', recipe)
    if (dest / 'bundle/files.json').exists():
        verify(dest)
        return dest
    exterior.OUT = dest
    current = game.host / 'Content/K01Cowl834'
    paths = [r['asset'] for r in recipe['rows'].values()]
    with exterior.reserve('cook'):
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        assert not current.exists(), current
        with exterior.stage(deps), ExitStack() as cleanup:
            folders = sorted({(game.host / exterior.relative(asset)).parent for asset in donors})
            for folder in sorted({d.parent for d in folders}) + folders:
                assert not folder.exists(), folder
                folder.mkdir()
                cleanup.callback(folder.rmdir)
            for asset, src in donors.items():
                target = game.host / exterior.relative(asset)
                shutil.copy2(src, target)
                cleanup.callback(target.unlink)
            try:
                for phase in ('import', 'reopen'):
                    exterior.observe_stop_request()
                    command = [str(game.engine / 'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                               '-script=' + str(HERE / 'native.py'), *game.guard.FLAGS]
                    env = dict(os.environ, WF_K01_COWL835=str(dest), WF_EXTERIOR_LAB=str(LAB), WF_EXTERIOR_PHASE=phase,
                               WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
                    game.run_tool(command, game.host, phase, dest, env)
                    assert (dest / (phase + '.json')).is_file(), dest / (phase + '.log')
                assert game.read(dest / 'reopen.json') == game.read(dest / 'import.json')
                game.write(dest / 'asset.json', dict(asset=paths[0], cookSinglePackageNoRefs=True))
                game.bundle(dest, Path(paths[0][6:]), 'K01Cowl835_' + key, assets_only=True,
                            extra_assets=paths[1:], container_name=CONTAINER)
                verify(dest)
            finally:
                if current.exists():
                    archive = dest / ('native' if (dest / 'overlay.json').exists() else f'partial-{os.getpid()}')
                    assert not archive.exists()
                    current.rename(archive)
    return dest


if __name__ == '__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    use_host_shell()
    OUT.mkdir(exist_ok=True)
    with background_scope(OUT / 'assets', task='K01 MAIN835 isolated native verification and cook'):
        print(stage(), flush=True)

