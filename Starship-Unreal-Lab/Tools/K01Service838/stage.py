"""Cook the service elbow, pump and four vanes in both shoulder meshes over the complete MAIN837 isolated build."""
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
from service_wall_b3_client import packet
sys.path.insert(0, str(LAB/'Tools'))
from K01Shoulder836.stage import materials

EVIDENCE = LAB / 'Automation/Evidence'
BASE = EVIDENCE / 'K01Shoulder837/assets/caa0d98d6501/mounted'
OUT = EVIDENCE / 'K01Service838'
SCOPE = '/Game/K01ShellMatch830'
NAMES = ('part_02487', 'part_02488')
CONTAINER = 'zzzzK01Shoulder838_5_P'


def recipe():
    rows = game.read(HERE/'model/manifest.json')['parts']
    assert set(rows) == set(NAMES)
    assert game.digest(BASE/'files.json') == game.read(EVIDENCE/'K01Shoulder837/playable.json')['bundleSha256']
    base_rows = game.read(BASE.parent/'recipe.json')['rows']
    old = game.read(BASE.parent/'reopen.json')
    pivots = game.read(LAB/'Tools/K01ShellMatch830/shoulder/manifest.json')['parts']
    for key, row in rows.items():
        assert row['asset'] == SCOPE+'/Meshes/'+key and row['slotAssets'] == old[key]['bindings']
        assert row['slots'] == old[key]['slots'], (key, row['slots'], old[key]['slots'])
        assert row['uvChannels'] == old[key]['uvChannels'] and row['orientationWitnessesLocalCm']
        assert row['sha256'] != base_rows[key]['sha256']
        row['sourcePivotCm'] = pivots[key]['pivot']
        assert max(abs(a-b) for a,b in zip(row['pivotCm'],row['sourcePivotCm'],strict=True)) < .01
        source = (HERE/'model'/row['fbx']).resolve(strict=True)
        assert source.is_relative_to(HERE/'model') and game.digest(source) == row['sha256']
        row['fbx'] = str(source)
    donors, deps, atlases = materials()
    info = dict(rows=rows, atlases=atlases, importer=game.digest(HERE/'native.py'),
                baseMounted=game.digest(BASE/'files.json'), container=CONTAINER,
                donors={k:game.digest(v) for k,v in donors.items()},
                dependencies={k.as_posix():game.digest(v) for k,v in deps.items()})
    return info, donors, deps


def deliver(dest):
    native = game.read(dest/'reopen.json')
    assert native == game.read(dest/'import.json')
    bundle = dest/'bundle'
    packages = {line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
                for line in (bundle/'io.txt').read_text('utf8').splitlines()}
    assert packages == {a['asset'].removeprefix('/Game/') for a in native.values()}
    files = game.read(bundle/'files.json')
    assert set(files) == {CONTAINER+ext for ext in ('.pak','.ucas','.utoc')}
    mounted = packet(BASE, bundle, dest/'mounted')
    rows = game.read(dest/'recipe.json')['rows']
    receipt = dict(baseMounted=str(BASE), baseMountedSHA256=game.digest(BASE/'files.json'),
                   container=CONTAINER, bundleSHA256=game.digest(bundle/'files.json'),
                   mountedSHA256=game.digest(mounted/'files.json'), reopenSHA256=game.digest(dest/'reopen.json'),
                   parts={k:dict(asset=v['asset'],triangles=v['triangles'],fbxSHA256=rows[k]['sha256'],
                                 bindings=v['bindings']) for k,v in native.items()})
    game.write(dest/'overlay.json',receipt)


def stage():
    info, donors, deps = recipe()
    key = hashlib.sha256(json.dumps(info, sort_keys=True).encode()).hexdigest()[:12]
    dest = OUT/'assets'/key
    pinned = dest/'input'
    pinned.mkdir(parents=True,exist_ok=True)
    for row in info['rows'].values():
        source = Path(row['fbx'])
        local = pinned/source.name
        if not local.exists():
            shutil.copy2(source,local)
        assert game.digest(local) == row['sha256']
        row['fbx'] = str(local)
    game.write(dest/'recipe.json',info)
    if (dest/'bundle/files.json').is_file():
        deliver(dest)
        return dest
    exterior.OUT = dest
    root = game.host/'Content/K01ShellMatch830'
    paths = [info['rows'][k]['asset'] for k in NAMES]
    with exterior.reserve('cook'):
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        assert not root.exists(),root
        with exterior.stage(deps), ExitStack() as cleanup:
            root.mkdir()
            cleanup.callback(root.rmdir)
            for subfolder in ('Materials', 'Textures'):
                folder = root/subfolder
                folder.mkdir()
                cleanup.callback(folder.rmdir)
            for asset,src in donors.items():
                target = game.host/exterior.relative(asset)
                shutil.copy2(src,target)
                cleanup.callback(target.unlink)
            try:
                for phase in ('import','reopen'):
                    exterior.observe_stop_request()
                    args = [str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                            '-script='+str(HERE/'native.py'),*game.guard.FLAGS]
                    env = dict(os.environ,WF_K01_SERVICE838=str(dest),WF_EXTERIOR_LAB=str(LAB),
                               WF_EXTERIOR_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
                    game.run_tool(args,game.host,phase,dest,env)
                    assert (dest/(phase+'.json')).is_file(),dest/(phase+'.log')
                assert game.read(dest/'import.json') == game.read(dest/'reopen.json')
                game.write(dest/'asset.json', dict(asset=paths[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(paths[0][6:]),'K01Service838_'+key,assets_only=True,
                            extra_assets=paths[1:],container_name=CONTAINER)
            finally:
                meshes = root/'Meshes'
                if meshes.exists():
                    folder = dest/('native' if (dest/'bundle/files.json').is_file() else f'partial-{os.getpid()}')
                    folder.mkdir()
                    meshes.rename(folder/'Meshes')
    deliver(dest)
    return dest


if __name__ == '__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    OUT.mkdir(exist_ok=True)
    with background_scope(OUT/'assets',task='K01 MAIN838 zones 05/06 import, reopen and cook'):
        print(stage(),flush=True)
