import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
def run(height):
    c.OUT=E/'terminal';c.SHOTS={108:['approach-before','approach-after','seated-before','seated-after']}
    c.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=c.capture(height,normal=E/'normal')
    if not r.get('deferred'):write(E/'normal'/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    return r
if __name__=='__main__':print(run(int(sys.argv[1])))

