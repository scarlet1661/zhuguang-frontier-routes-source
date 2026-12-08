"""Same ordinary release, one natural-time representative route; no OS inputs."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Relay567';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
STATES=[p+'-'+v for p in ('mine','relay','hub') for v in ('approach','berth')]
def run():
    c.OUT=E/'terminal-route';c.SHOTS={108:STATES}
    c.native_identity=lambda:L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
    previous=c.campaign_flags
    c.campaign_flags=lambda version:['-WayfarerOuterRoute'] if version==567 else previous(version)
    r=c.capture(1080,normal=O)
    if r.get('passed'):c.write(E/'route1080.json',dict(r,resolution=[1920,1080],output=str(c.OUT/'shipping/1080'),normalEntry=True))
    return r
if __name__=='__main__':print({k:v for k,v in run().items() if k in ('passed','pid','sha256','deferred')})
