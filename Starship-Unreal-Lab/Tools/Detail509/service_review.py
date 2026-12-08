"""Admit a frozen P28 delivery and cook the cabinet for private review."""
import json
import os
from pathlib import Path
import sys

from cooling_a_service import STOCK, STOCK_SHA, compare, triangles
import service_capture as capture

game = capture.game
PACKAGE = STOCK.parents[2]/'candidate-p28-cooling-a-service'
EVIDENCE = capture.lab/'Automation/Evidence/Detail509/cooling-a-service/private'


def admit(sha):
    manifest = PACKAGE/'SHA256SUMS.txt'
    assert game.digest(manifest) == sha
    paths = {}
    for line in manifest.read_text('utf-8-sig').splitlines():
        digest, name = line.split(maxsplit=1)
        path = (PACKAGE/name).resolve()
        assert path.is_relative_to(PACKAGE.resolve()) and path not in paths and game.digest(path) == digest, name
        paths[path] = digest
    assert set(paths) == {p.resolve() for p in PACKAGE.rglob('*') if p.is_file() and p != manifest}
    bindings = game.read(PACKAGE/'data/bindings.json')
    mesh = bindings['mesh']['SM_C03_Cooling_A']
    def file(entry, key):
        path = (PACKAGE/entry[key]).resolve()
        assert paths[path] == entry['sha256']
        return str(path)
    fbx = file(mesh, 'fbx')
    geom = triangles(Path(fbx))
    assert game.digest(STOCK) == STOCK_SHA
    bounds = [geom.min(axis=(0, 1)), geom.max(axis=(0, 1))]
    stock = triangles(STOCK)
    assert (bounds[0] >= stock.min(axis=(0, 1))-.01).all() and (bounds[1] <= stock.max(axis=(0, 1))+.01).all()
    views = game.read(STOCK.parents[1]/'data/views.json')
    assert views == game.read(PACKAGE/'data/views.json')
    rays = compare(stock, geom, views)
    folder = EVIDENCE/sha
    folder.mkdir(parents=True, exist_ok=True)
    game.write(folder/'geometry.json', dict(samples=rays, boundsCm=[p.tolist() for p in bounds]))
    if any(r['reviewPoints'] for r in rays.values()):
        raise ValueError(f'Service surface or sightline changed. Review {folder/"geometry.json"}')
    assert [s['slot'] for s in mesh['slots']] == ['mat_0028','mat_0003']
    assert [s['instance'] for s in mesh['slots']] == ['MI_C03_CoolingA']*2
    spec = dict(manifestSHA256=sha, fbx=fbx, lod1=file(mesh['LOD1'], 'fbx'), triangles=len(geom),
                textures={param:file(bindings['textures']['T_C03_CoolingA_'+suffix], 'file')
                          for param,suffix in [('BaseColor','BC'),('Normal','N'),('ORM','ORM')]},
                materialNames=[s['instance'] for s in mesh['slots']])
    assert game.read(PACKAGE/'reports/check-p28.json')['passed']
    game.write(folder/'source.json', spec)
    return folder


def run(sha):
    folder = admit(sha)
    capture.observe_stop_request()
    with capture.reserve('texture', timeout=60):
        for phase in ('import','reopen'):
            if (folder/(phase+'.json')).exists():
                continue
            game.guard.idle(game.host)
            env = dict(os.environ, WF_COOLING_A_REVIEW=str(folder), WF_COOLING_A_PHASE=phase,
                       WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                           '-script='+str(Path(__file__).with_name('import_service_assets.py').resolve()),
                           *game.guard.FLAGS], game.host, phase, folder, env)
            assert (folder/(phase+'.json')).is_file(), phase
    native = game.read(folder/'reopen.json')
    assert native == game.read(folder/'import.json') and native['manifestSHA256'] == sha
    asset = native['asset']
    deps = {mat['material'].split('.')[0] for row in native['sections'] for mat in row}
    deps.update(p.split('.')[0] for p in native['textures'].values())
    assert len(deps) == 4
    game.write(folder/'asset.json', native | dict(cookSinglePackageNoRefs=True))
    bindings = game.read(capture.lab/'Content/Vessels/C03/bindings.json')
    row, = [r for r in bindings['scene']['meshes'] if r['id']=='SM_C03_Cooling_A']
    assert row['path'] == '/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Cooling_A.SM_C03_Cooling_A'
    row['path'] = asset+'.SM_C03_Cooling_A'
    if not (folder/'bundle/files.json').exists():
        game.bundle(folder, Path(asset[6:]), 'CoolingService'+sha[:16], assembly=bindings,
                    extra_assets=sorted(deps), assembly_mount='Vessels/C03/bindings.json', container_name='CoolingService_9_P')
    assert game.read(folder/'bundle/assembly.json') == bindings
    for height in (720,1080):
        capture.main(height, folder/'bundle', row['path'])


if __name__ == '__main__':
    if sys.argv[1] == 'admit':
        print(admit(sys.argv[2]))
    elif sys.argv[1] == 'review':
        run(sys.argv[2])
