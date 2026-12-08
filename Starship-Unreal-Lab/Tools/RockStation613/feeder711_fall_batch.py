"""Batch import entry for the Feeder711 intermittent-fall assets (1 fixed + 38 ore stones): TWO editor launches per batch.
create: one UnrealEditor-Cmd process creates and saves all 39 assets (bin_bridge_batch.py -> bin_bridge_asset.py, batch split), then exits;
reopen: a fresh process reopens all 39 from disk and repeats the importer's readback. Per-asset create.json / reopen.json stay in each work
folder; batch-create.json / batch-reopen.json name the first failing asset and phase. The frozen package is only read.
Needs the batch split of bin_bridge_asset.py. Usage (from Tools/RockStation613): python feeder711_fall_batch.py prepare | native | table"""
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
    listing = []
    for a in manifest():
        dest = WORK / a['name']; dest.mkdir(exist_ok=True)
        spec = game.read(PKG / a['dir'] / 'input.json')
        assert spec['asset'] == a['asset'] and spec['asset'].startswith('/Game/World428/Feeder711/Batch/')
        assert sha(spec['obj']['path']) == spec['obj']['sha256'] and sha(spec['uv0']['path']) == spec['uv0']['sha256']
        shutil.copy2(PKG / a['dir'] / 'input.json', dest / 'input.json')
        listing.append(dict(name=a['name'], asset=a['asset'], dir=str(dest)))
    game.write(WORK / 'batch-list.json', dict(package=str(PKG), assets=listing))


def native():
    observe_stop_request()
    assets = manifest()
    listing = game.read(WORK / 'batch-list.json')['assets']
    assert [a['name'] for a in listing] == [a['name'] for a in assets]
    for phase in ('create', 'reopen'):
        summary = WORK / ('batch-' + phase + '.json')
        done = summary.exists() and game.read(summary)['ok'] and game.read(summary)['completed'] == len(assets)
        if not done or phase == 'reopen':
            if summary.exists(): summary.unlink()
            game.guard.idle(game.host)
            try:
                with reserve('texture'):
                    game.run_tool([str(game.engine / 'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                        '-script=' + str(Path(__file__).with_name('bin_bridge_batch.py')), *game.guard.FLAGS],
                        game.host, 'batch-' + phase, WORK, dict(os.environ, WF637_LAB=str(game.lab), WF637_PHASE=phase,
                        WF711_BATCH_LIST=str(WORK / 'batch-list.json'), WAYFARER_COMMANDLET='1'))
            except Exception as error:
                failed = game.read(summary)['failure'] if summary.exists() else None
                raise RuntimeError('feeder711 batch %s failed%s' % (phase, ' at %s (%s)' % (failed['name'], failed['phase']) if failed else '')) from error
        s = game.read(summary)
        if not s['ok']: raise RuntimeError('feeder711 batch %s failed at %s (%s): %s' % (phase, s['failure']['name'], s['failure']['phase'], s['failure']['error']))
        assert s['phase'] == phase and s['completed'] == len(assets) and len({r['asset'] for r in s['assets']}) == len(assets)
        for a in assets:
            dest = WORK / a['name']; got = game.read(dest / (phase + '.json')); spec = game.read(dest / 'input.json')
            assert got['asset'] == spec['asset'] and got['objSHA'] == spec['obj']['sha256'] and got['counts'] == spec['counts'], a['name']
            assert got['collisionTriangles'] is False and got['simpleColliders'] == 0, a['name']
            if phase == 'reopen': assert got == game.read(dest / 'create.json'), a['name']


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
