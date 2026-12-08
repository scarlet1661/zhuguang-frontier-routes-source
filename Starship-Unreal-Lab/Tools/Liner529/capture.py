import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner
if __name__=='__main__':
    height=int(sys.argv[1]);runner.OUT=E/'terminal';runner.SHOTS={108:STATES}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    result=runner.capture(height,normal=E/'normal')
    if result['passed']:
        result.update(normalEntry=True,resolution=[height*16//9,height],output=str(E/f'terminal/shipping/{height}'))
        write(E/f'normal/client{height}.json',result)
    print(result)
