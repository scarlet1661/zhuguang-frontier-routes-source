"""TEXT ONLY (Claude, not executed): batch import entry for the Feeder711 intermittent-fall assets (1 fixed + 38 ore stones).
Follows Tools/RockStation613/feeder711_rotor.py native(). Needs apply/bin_bridge_asset-batch.patch. The frozen package is only read:
each asset's input.json is copied to a work folder under the splash evidence, the existing importer writes create.json / reopen.json there.
Usage (from Tools/RockStation613): python feeder711_fall_batch.py prepare | native | table"""
import os
import shutil
import sys
import hashlib
from pathlib import Path
from feeder711_splash import out, game
from candidate_review import observe_stop_request
from Workflow.resource_budget import reserve

PKG = game.lab.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/import-feeder-fall-batch-p0'
WORK = out / 'batch/import'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def manifest():
    sums = (PKG / 'SHA256SUMS.txt').read_text('utf8').splitlines()
    for line in sums:
        h, name = line.split('  ', 1)
        assert sha(PKG / name) == h, name
    return game.read(PKG / 'batch/batch.json')['importOrder']


def prepare():
    WORK.mkdir(parents=True, exist_ok=True)
    for a in manifest():
        dest = WORK / a['name']; dest.mkdir(exist_ok=True)
        spec = game.read(PKG / a['dir'] / 'input.json')
        assert spec['asset'] == a['asset'] and spec['asset'].startswith('/Game/World428/Feeder711/Batch/')
        assert sha(spec['obj']['path']) == spec['obj']['sha256'] and sha(spec['uv0']['path']) == spec['uv0']['sha256']
        shutil.copy2(PKG / a['dir'] / 'input.json', dest / 'input.json')


def native():
    observe_stop_request()
    assets = manifest()
    for phase in ('create', 'reopen'):
        for a in assets:
            dest = WORK / a['name']
            if not (dest / (phase + '.json')).exists():
                game.guard.idle(game.host)
                with reserve('texture'):
                    game.run_tool([str(game.engine / 'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                        '-script=' + str(Path(__file__).with_name('bin_bridge_asset.py')), *game.guard.FLAGS],
                        game.host, phase, dest, dict(os.environ, WF637_LAB=str(game.lab), WF637_PHASE=phase, WF711_FEEDER='1',
                        WF711_ATLAS='1', WF711_SPLIT='batch', WF711_BATCH=str(dest), WAYFARER_COMMANDLET='1'))
            got = game.read(dest / (phase + '.json')); spec = game.read(dest / 'input.json')
            assert got['asset'] == spec['asset'] and got['objSHA'] == spec['obj']['sha256'] and got['counts'] == spec['counts']
            assert got['collisionTriangles'] is False and got['simpleColliders'] == 0
            if phase == 'reopen': assert got == game.read(dest / 'create.json')


def table():
    t = game.read(PKG / 'batch/ore-table.json')
    rows = []
    for s in t['stones']:
        made = game.read(WORK / ('ore-%02d' % (s['reuseOf'] if s['reuseOf'] is not None else s['id'])) / 'reopen.json')
        rows.append(dict(id=s['id'], asset=s['asset'], localOriginUeCm=s['localOriginUeCm'], localBoundsCm=made['boundsCm']))
    fixed = game.read(WORK / 'fixed-guard/reopen.json')
    game.write(WORK / 'import-table.json', dict(basis=t['basis'], fixed=dict(asset=fixed['asset'], localOriginUeCm=[0, 0, 0], counts=fixed['counts']), stones=rows))


if __name__ == '__main__':
    {'prepare': prepare, 'native': native, 'table': table}[sys.argv[1]]()
