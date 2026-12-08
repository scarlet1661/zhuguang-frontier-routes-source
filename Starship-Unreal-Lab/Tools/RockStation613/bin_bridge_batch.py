"""Run the existing bin_bridge_asset.py for every asset of one Feeder711 batch inside ONE editor process.
Phase comes from WF637_PHASE (create | reopen); the asset list from WF711_BATCH_LIST (batch-list.json written by feeder711_fall_batch.py prepare).
Each asset runs the unchanged importer (runpy, batch split) with its own WF711_BATCH work folder; the importer itself saves (create) or reopens
from disk and checks the wedges, materials, section collision and simple collision (reopen in a fresh process). Stops at the first failure and
records its name and phase; writes batch-<phase>.json next to the list. WF711_BATCH_SCRIPT may point to a stand-in importer for dry runs."""
import json
import os
import runpy
import traceback
from pathlib import Path

listing = Path(os.environ['WF711_BATCH_LIST'])
phase = os.environ['WF637_PHASE']
assert phase in ('create', 'reopen'), phase
script = os.environ.get('WF711_BATCH_SCRIPT') or str(Path(__file__).with_name('bin_bridge_asset.py'))
items = json.loads(listing.read_bytes())['assets']
assert len({i['asset'] for i in items}) == len({i['name'] for i in items}) == len(items)
done, failure = [], None
for item in items:
    folder = Path(item['dir'])
    record = folder / (phase + '.json')
    # create: an asset whose create.json exists was already saved by an earlier batch (same rule as the per-asset loop it replaces);
    # reopen: always read from disk again.
    if phase == 'reopen' and record.exists(): record.unlink()
    os.environ.update(WF711_FEEDER='1', WF711_ATLAS='1', WF711_SPLIT='batch', WF711_BATCH=str(folder))
    for key in ('WF711_SHIELD', 'WF637_FINISH', 'WF698_LADDER'): os.environ.pop(key, None)
    try:
        if not record.exists(): runpy.run_path(script, run_name='__feeder711_batch__')
        got = json.loads(record.read_bytes())
        assert got['asset'] == item['asset'], (got['asset'], item['asset'])
        done.append(dict(name=item['name'], asset=got['asset'], objSHA=got['objSHA'], counts=got['counts'],
                         collisionTriangles=got['collisionTriangles'], simpleColliders=got['simpleColliders']))
    except BaseException as error:
        failure = dict(name=item['name'], phase=phase, asset=item['asset'], error=repr(error), trace=traceback.format_exc()[-4000:])
        break
summary = dict(phase=phase, pid=os.getpid(), expected=len(items), completed=len(done), ok=failure is None, assets=done, failure=failure)
(listing.parent / ('batch-' + phase + '.json')).write_text(json.dumps(summary, indent=1), 'utf8')
if failure: raise SystemExit('feeder711 batch %s failed at %s' % (phase, failure['name']))
