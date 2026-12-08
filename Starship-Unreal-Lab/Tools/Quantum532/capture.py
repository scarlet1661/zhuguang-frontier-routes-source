import json
import sys
from pathlib import Path

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Quantum532'
O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner

if __name__=='__main__':
    runner.OUT=E/'terminal'
    runner.SHOTS={108:['quantum-exterior']}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    result=runner.capture(1080,normal=O)
    if result['passed']:
        result.update(normalEntry=True,resolution=[1920,1080],diagnosticOnly=True,output=str(E/'terminal/shipping/1080'))
        (O/'client1080.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result)
