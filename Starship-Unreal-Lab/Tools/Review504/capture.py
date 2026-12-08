import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review504';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
def run(height):
    c.OUT=E/'client/terminal';c.SHOTS={126:['equipment-before','equipment-lod0','equipment-lod1','equipment-lod2']}
    c.native_identity=lambda:L/'Automation/Evidence/Review500/industrial-seed.json'
    r=c.capture(height,normal=O)
    if not r.get('deferred'):c.write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    return r
if __name__=='__main__':print(run(int(sys.argv[-1])))
