import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockEnvironment585'
O = E / 'normal'
sys.path.insert(0, str(L / 'Tools'))
from Session370 import capture as c
from RockEnvironment585.check_frames import STATES

c.OUT = E / 'terminal'
c.SHOTS = {108: STATES}
c.native_identity = lambda: L / 'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
h = int(sys.argv[1])
assert h in (720, 1080)
r = c.capture(h, normal=O)
if r.get('passed'):
    p = E / f'terminal/shipping/{h}/phase-108.json'
    b = p.read_bytes()
    native = json.loads(b.decode('utf-16' if b.startswith(b'\xff\xfe') else 'utf8'))['presentationMetrics']
    c.write(O / f'client{h}.json', dict(r, resolution=[h * 16 // 9, h],
        output=str(c.OUT / f'shipping/{h}'), normalEntry=True, environmentChecks=native['checks'],
        sourceHashes=json.loads((O / 'acceptance-plan.json').read_bytes())['sourceHashes']))
print({k: v for k, v in r.items() if k in ('passed', 'pid', 'sha256', 'deferred')})
