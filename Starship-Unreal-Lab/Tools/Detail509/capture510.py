"""One normal-client four-image comparison per resolution, synthetic save only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Detail509';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
SHOTS={108:['aisle-before','aisle-after','service-before','service-after']}
def run(height):
    c.OUT=E/'terminal-r1';c.SHOTS=SHOTS
    c.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=c.capture(height,normal=O)
    if not r.get('deferred'):c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    return r
if __name__=='__main__':print(run(int(sys.argv[1])))
