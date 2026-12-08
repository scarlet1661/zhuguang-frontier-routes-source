"""Two-resolution corrected ordinary route; existing destinations and orbit."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Relay567';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
c.OUT=E/'terminal-route-r2';c.SHOTS={108:[p+'-'+v for p in ('mine','relay','hub') for v in ('approach','berth')]}
c.native_identity=lambda:L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
previous=c.campaign_flags
c.campaign_flags=lambda version:['-WayfarerOuterRoute'] if version==567 else previous(version)
height=int(sys.argv[1]);assert height in (720,1080)
r=c.capture(height,normal=O)
if r.get('passed'):
    c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
print({k:v for k,v in r.items() if k in ('passed','pid','sha256','deferred')})
