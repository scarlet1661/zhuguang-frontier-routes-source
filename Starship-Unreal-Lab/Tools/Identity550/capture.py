import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Identity550';O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Session370 import capture as c
def seed():
    p=L/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
    assert c.sha(p)=='f62970ae4326a6cc44b269447cfc0023ac45c5f8d8e8c1f35b208b53476c5d4a';return p
if __name__=='__main__':
    h=int(sys.argv[1]);c.OUT=E/'terminal';c.SHOTS={108:['identity-oblique-before','identity-oblique-after','identity-rear-before','identity-rear-after']};c.native_identity=seed
    r=c.capture(h,normal=O)
    if r['passed']:
        r.update(normalEntry=True,resolution=[h*16//9,h],output=str(E/f'terminal/shipping/{h}'));c.write(O/f'client{h}.json',r)
    print({k:r.get(k) for k in ('passed','sha256','pid','output')})
