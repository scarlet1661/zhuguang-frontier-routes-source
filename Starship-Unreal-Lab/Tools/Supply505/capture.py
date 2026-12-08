import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505';O=E/'normal-r1';sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c

def run(height):
    c.OUT=E/'client/terminal-r1';c.SHOTS={125:['supply-final-terms'],126:['supply-delivery-refused','supply-final-ledger']}
    c.native_identity=lambda:Path(c.read(E/'native-current.json')['folder'])/'final-offer-state.json'
    r=c.capture(height,normal=O)
    if not r.get('deferred'):c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    return r
if __name__=='__main__':print(run(int(sys.argv[-1])))
