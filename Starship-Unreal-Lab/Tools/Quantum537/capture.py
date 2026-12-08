import sys,json
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Quantum537';O=E/'normal'
sys.path.insert(0,str(L/'Tools'));from Session370 import capture as runner
if __name__=='__main__':
    h=int(sys.argv[1]);runner.OUT=E/'terminal';runner.SHOTS={108:[f'{p}-{v}' for p in ('depart','quantum','approach') for v in ('cockpit','exterior')]}
    runner.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=runner.capture(h,normal=O)
    if r['passed']:
        r.update(normalEntry=True,resolution=[h*16//9,h],output=str(E/f'terminal/shipping/{h}'))
        (O/f'client{h}.json').write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
    print(r)
