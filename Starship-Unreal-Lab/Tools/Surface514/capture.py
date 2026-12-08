"""Read-only ordinary client front/rear material comparisons, 720/1080."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface514';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
STATES=['front-before','front-after','rear-before','rear-after']
def run(height):
    c.OUT=E/'terminal';c.SHOTS={108:STATES}
    c.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=c.capture(height,normal=O)
    if not r.get('deferred'):c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    return r
if __name__=='__main__':print(run(int(sys.argv[1])))
