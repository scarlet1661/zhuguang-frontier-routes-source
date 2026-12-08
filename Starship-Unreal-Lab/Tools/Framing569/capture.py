"""Four camera comparisons and focused inputs in one ordinary trip per resolution."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Framing569';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
c.OUT=E/'terminal-r1';c.SHOTS={108:[p+'-'+v for p in ('approach','berth') for v in ('before','after')]}
c.native_identity=lambda:L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
height=int(sys.argv[1]);assert height in (720,1080)
r=c.capture(height,normal=O)
if r.get('passed'):
 c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
print({k:v for k,v in r.items() if k in ('passed','pid','sha256','deferred')})
