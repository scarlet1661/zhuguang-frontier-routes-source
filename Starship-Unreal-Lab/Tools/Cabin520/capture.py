import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner
if __name__=='__main__':
    height=int(sys.argv[1]);runner.OUT=E/'terminal';runner.SHOTS={108:STATES}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=runner.capture(height,normal=O)
    if not r.get('deferred'):write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(E/f'terminal/shipping/{height}'),normalEntry=True))
    print(r)
