"""MAIN399 ordinary client: procurement failure/retry, device use and process reopen."""
import ctypes,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Repair399';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={116:['pump-buy-failed','pump-stocked','pump-installed'],117:['pump-reopen']}

def seed():
    pin=core.read(E/'native-current.json');run=Path(pin['folder'])
    assert pin['sources']==core.sources()
    journey=core.read(run/'journey.json');assert journey['passed']
    d=journey['finalState'];e=d['economy']
    assert d['credits']==890 and e['pump_cores']==1 and e['ledger'][-1]['kind']=='pump_buy'
    e['ledger'].pop();e.pop('pump_cores');e.pop('pump_issued');d['credits']=1010;d['journal']=[]
    d['voyage'].pop('pump_inventory');d['voyage'].pop('pump_install')
    p=E/'shipping-seed.json'
    if p.exists():assert core.read(p)==d
    else:core.write(p,d)
    return p

def configure():
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed

def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);configure()
    r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(json.dumps(r));return
    phases=[core.read(core.OUT/f'shipping/{h}/phase-{n}.json')['presentationMetrics'] for n in SHOTS]
    assert all(p['passed'] and p['transactionRecovery'] and p['normalEntry'] for p in phases)
    core.write(OUT/f'pump{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),normalEntry=True,transactionRecovery=True))
    print(dict(passed=True,height=h,pictures=4))

if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
