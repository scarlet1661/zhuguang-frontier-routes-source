import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577';O=E/'normal-r11'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
from Surface577.check_band_frames import STATES
c.OUT=E/'terminal-r11';c.SHOTS={108:STATES}
c.native_identity=lambda:L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
original_flags=c.campaign_flags
c.campaign_flags=lambda v:['-WayfarerRockBand577'] if v==577 else original_flags(v)
h=int(sys.argv[1]);assert h in (720,1080)
r=c.capture(h,normal=O)
if r.get('passed'):c.write(O/f'client{h}.json',dict(r,resolution=[h*16//9,h],output=str(c.OUT/f'shipping/{h}'),normalEntry=True))
print({k:v for k,v in r.items() if k in ('passed','pid','sha256','deferred')})
