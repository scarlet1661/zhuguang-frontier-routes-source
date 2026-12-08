import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Greenhouse548';O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Session370 import capture as runner
if __name__=='__main__':
    h=int(sys.argv[1]);runner.OUT=E/'terminal';runner.SHOTS={108:['greenhouse-exit-shortage','greenhouse-mid-restoring','greenhouse-warehouse-recovered']}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=runner.capture(h,normal=O)
    if r['passed']:
        r.update(normalEntry=True,resolution=[h*16//9,h],output=str(E/f'terminal/shipping/{h}'));runner.write(O/f'client{h}.json',r)
    print({k:r.get(k) for k in ('passed','sha256','pid','output')})
