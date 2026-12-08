import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Relay567';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
STATES=[v+'-'+p for v in ('deck-damaged','berth-damaged','berth-restored') for p in ('before','after')]
def run(height):
    c.OUT=E/'terminal';c.SHOTS={108:STATES}
    c.native_identity=lambda:L/'Automation/Evidence/Relay435/native/20261110-190919-990478/before-install.json'
    r=c.capture(height,normal=O)
    if r.get('passed'):c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    return r
if __name__=='__main__':print({k:v for k,v in run(int(sys.argv[1])).items() if k in ('passed','pid','sha256','deferred')})
