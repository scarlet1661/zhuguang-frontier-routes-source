"""Ordinary MAIN403 client: actual freight pursuit, two process handoff, three views."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Pursuit403';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={122:['freight-pursuit'],123:['freight-rendezvous','freight-settled']}
def seed():
    pin=core.read(E/'native-current.json');run=Path(pin['folder'])
    assert pin['sources']==core.sources() and core.read(run/'journey.json')['passed']
    return run/'shipping-seed.json'
def configure():
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);configure();r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(r);return
    a=core.read(core.OUT/f'shipping/{h}/phase-122.json')['presentationMetrics']
    b=core.read(core.OUT/f'shipping/{h}/phase-123.json')['presentationMetrics']
    assert a['passed'] and b['passed'] and a['finalState']==b['loadedState']
    assert a['transactionRecovery'] and a['flightHandoff'] and b['flightHandoff']
    assert b['finalState']['stage']=='settled' and b['finalState']['credits']==2090
    core.write(OUT/f'pursuit{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),
        normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,crossProcessFreight=True,flightHandoff=True,
        finalBalance=b['finalState']['credits'],settlement=b['finalState']['receipt'],manualHelmTest=False))
    print(dict(passed=True,height=h,pictures=3,finalBalance=b['finalState']['credits']))
if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
