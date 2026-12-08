import argparse
import json
import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Quantum536'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--height',type=int,choices=(720,1080),default=1080);args=p.parse_args()
    runner.OUT=E/'terminal';runner.SHOTS={108:['quantum-control','quantum-depth-probe']}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    result=runner.capture(args.height,normal=E/'normal')
    if result['passed']:
        result.update(normalEntry=True,resolution=[args.height*16//9,args.height],diagnosticOnly=True,output=str(E/f'terminal/shipping/{args.height}'))
        (E/f'normal/client{args.height}.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result)
