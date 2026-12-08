"""Ordinary MAIN401 EXE, one high-risk voyage and a paid-repair process handoff."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Recovery401';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={119:['highrisk-yard-quote','yard-save-failed','yard-restored'],120:['highrisk-settled']}
def seed():
    pin=core.read(E/'native-current.json');run=Path(pin['folder'])
    assert pin['sources']==core.sources() and core.read(run/'journey.json')['passed']
    return run/'shipping-seed.json'
def configure():
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);configure();r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(r);return
    a=core.read(core.OUT/f'shipping/{h}/phase-119.json')['presentationMetrics']
    b=core.read(core.OUT/f'shipping/{h}/phase-120.json')['presentationMetrics']
    assert a['passed'] and b['passed'] and a['finalState']==b['loadedState']
    s=b['finalState'];assert s['stage']=='settled' and s['ship_drive']['starboard_drive']['capacity']==1
    entries=[row for row in s['economy']['ledger'] if row['kind']=='yard_repair'];assert len(entries)==1
    core.write(OUT/f'recovery{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),
        normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,crossProcessFreight=True,flightHandoff=True,
        yardCost=-entries[0]['delta'],finalBalance=s['credits'],settlement=s['receipt'],manualHelmTest=False))
    print(dict(passed=True,height=h,pictures=4,finalBalance=s['credits']))
if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
