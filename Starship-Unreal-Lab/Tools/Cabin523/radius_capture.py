"""One ordinary 1080p baseline/candidate diagnostic, no desktop installation."""
import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner
if __name__=='__main__':
    runner.OUT=L/'Automation/Evidence/Cabin523/terminal'
    runner.SHOTS={108:['stairs-radius12','stairs-radius2']}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    result=runner.capture(1080,normal=L/'Automation/Evidence/Cabin523/normal')
    print(result)
