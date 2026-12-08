"""One ordinary-client freight path per resolution, independent test profile."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Progression424';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['bulk-capacity','bulk-loaded'],126:['bulk-delivery-failed']}
def seed():
    run=Path(core.read(E/'native-current.json')['folder'])
    assert core.read(run/'journey.json')['passed']
    p=run/'unlocked-seed.json';d=core.read(p)
    assert d['flight']['dock']=='haven' and d['stage']=='available'
    return p
def run(height):
    ctypes.windll.kernel32.SetErrorMode(0x8003);core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    a=core.read(core.OUT/f'shipping/{height}/phase-125.json')['presentationMetrics']
    b=core.read(core.OUT/f'shipping/{height}/phase-126.json')['presentationMetrics']
    assert a['passed'] and b['passed'] and a['flightHandoff'] and b['transactionRecovery']
    assert a['finalState']==b['loadedState'] and b['finalState']['stage']=='settled'
    core.write(OUT/f'progression{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
    return dict(passed=True,height=height,pictures=3)
if __name__=='__main__':print(run(int(sys.argv[1])))
