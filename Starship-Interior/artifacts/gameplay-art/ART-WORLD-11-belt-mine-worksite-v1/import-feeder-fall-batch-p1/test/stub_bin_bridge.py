"""Stand-in for bin_bridge_asset.py (no Unreal): reads the same environment and input.json, logs (pid, phase, asset) to a ledger, writes the same
<phase>.json fields the real importer writes, and fails on purpose when FAKE_FAIL == '<name>:<phase>'."""
import json, os
from pathlib import Path
folder = Path(os.environ['WF711_BATCH']); phase = os.environ['WF637_PHASE']; spec = json.loads((folder / 'input.json').read_bytes())
assert os.environ['WF711_SPLIT'] == 'batch' and os.environ['WF711_FEEDER'] == '1' and os.environ['WF711_ATLAS'] == '1'
with open(os.environ['FAKE_LEDGER'], 'a', encoding='utf8') as f: f.write(json.dumps(dict(pid=os.getpid(), phase=phase, name=folder.name, asset=spec['asset'])) + '\n')
if os.environ.get('FAKE_FAIL') == folder.name + ':' + phase: raise AssertionError('stand-in failure for %s at %s' % (folder.name, phase))
(folder / (phase + '.json')).write_text(json.dumps(dict(asset=spec['asset'], counts=spec['counts'], materials=[m + '.' + m.rsplit('/', 1)[1] for m in spec['materials']],
    boundsCm=[[0, 0, 0], [1, 1, 1]], collisionTriangles=False, simpleColliders=0, objSHA=spec['obj']['sha256']), indent=2), 'utf8')
