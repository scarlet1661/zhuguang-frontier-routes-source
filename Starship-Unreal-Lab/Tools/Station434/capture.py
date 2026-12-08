"""Three representative station views; original ordinary client, no OS input."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Station434';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['station-entry','station-services','station-return'],126:[]}

def seed():
    proof=core.read(E/'native-current.json');assert proof['passed'] and proof['hostRestored']
    return Path(proof['folder'])/'station-start.json'

def run(height):
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    a=core.read(core.OUT/f'shipping/{height}/phase-125.json')['presentationMetrics']
    b=core.read(core.OUT/f'shipping/{height}/phase-126.json')['presentationMetrics']
    assert a['passed'] and b['passed'] and a['walkingTest'] and a['transactionRecovery'] and a['flightHandoff']
    assert a['finalState']==b['loadedState'] and b['finalState']['flight']['dock']=='haven'
    core.write(OUT/f'station{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,stationWalking=True))
    return dict(passed=True,height=height,pictures=3)

if __name__=='__main__':print(run(int(sys.argv[1])))
