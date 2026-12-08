import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route553';O=E/'normal-r1'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Session370 import capture as c
def seed():
    p=L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    assert c.sha(p)=='12c37bf6c267f962d4eb02a54e7602e7bd48db14a800be2a8b00d1c702a93a1f';return p
if __name__=='__main__':
    h=int(sys.argv[1]);c.OUT=E/'terminal';c.SHOTS={108:[a+'-'+b for a in ('depart','quantum','approach') for b in ('cockpit','exterior')]};c.native_identity=seed
    r=c.capture(h,normal=O)
    if r['passed']:
        r.update(normalEntry=True,resolution=[h*16//9,h],output=str(E/f'terminal/shipping/{h}'));c.write(O/f'client{h}.json',r)
    print({k:r.get(k) for k in ('passed','sha256','pid','output')})
