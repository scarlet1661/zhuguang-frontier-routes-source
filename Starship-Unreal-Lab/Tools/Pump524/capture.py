import json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Pump524';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as runner
if __name__=='__main__':
    h=int(sys.argv[1]);runner.OUT=E/'terminal-r2';runner.SHOTS={108:['pump-waiting','pump-contact','pump-retracted']}
    runner.native_identity=lambda:Path(json.loads((E/'native-current.json').read_bytes())['folder'])/'pump-start.json'
    r=runner.capture(h,normal=O)
    if not r.get('deferred'):
        r.update(resolution=[h*16//9,h],output=str(E/f'terminal-r2/shipping/{h}'),normalEntry=True)
        (O/f'client{h}.json').write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
    print(r)
