import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner
if __name__=='__main__':
    runner.OUT=L/'Automation/Evidence/Cabin525/terminal'
    runner.SHOTS={108:[v+'-'+s for s in ('baseline','calibrated') for v in ('stairs','approach','seated')]}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    print(runner.capture(int(sys.argv[1]),normal=L/'Automation/Evidence/Cabin525/normal-r1'))
