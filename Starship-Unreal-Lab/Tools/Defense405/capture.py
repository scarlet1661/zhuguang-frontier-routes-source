import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Defense405';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['defense-save-failed','defense-first-shot'],126:['defense-safe']}
def seed():
    pin=core.read(E/'native-current.json');p=Path(pin['folder'])/'campaign-defense-seed.json'
    assert core.read(Path(pin['folder'])/'journey.json')['passed']
    d=core.read(p);assert d['voyage']['interception']['rules']==3 and d['voyage']['interception']['pursuit']['rules']==1
    return p
def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
    r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(r);return
    a=core.read(core.OUT/f'shipping/{h}/phase-125.json')['presentationMetrics']
    b=core.read(core.OUT/f'shipping/{h}/phase-126.json')['presentationMetrics']
    assert a['passed'] and b['passed'] and a['transactionRecovery'] and a['flightHandoff'] and b['flightHandoff'] and b['effectiveDefense']
    assert a['finalState']==b['loadedState'] and b['finalState']['credits']==2090
    core.write(OUT/f'defense{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,effectiveDefense=True))
    print(dict(passed=True,height=h,pictures=3))
if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
