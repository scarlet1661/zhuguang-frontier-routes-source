"""Ordinary no-window client: construction, supply and durable visual recovery."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Relay435';OUT=E/'normal-r2'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['relay-before','relay-save-failed','relay-installing'],126:['relay-restored','relay-services'],127:[]}
def seed():
    r=core.read(E/'native-current.json');assert r['passed'] and r['hostRestored']
    return Path(r['journeyFolder'])/'before-install.json'
def run(height):
    core.OUT=E/'terminal-r1';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    rows=[core.read(core.OUT/f'shipping/{height}/phase-{n}.json')['presentationMetrics'] for n in SHOTS]
    assert all(r['passed'] and r['normalEntry'] and r['transactionRecovery'] and r['flightHandoff'] and r['persistentFacility'] for r in rows)
    assert rows[0]['finalState']==rows[1]['loadedState'] and rows[1]['finalState']==rows[2]['loadedState']
    assert rows[2]['finalState']['economy']['relay_project']['stock']['parts']==7
    core.write(OUT/f'relay{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,persistentFacility=True))
    return dict(passed=True,height=height,pictures=5)
if __name__=='__main__':
    if sys.argv[1]=='gate':core.OUT=E;print(core.gate()[1])
    else:print(run(int(sys.argv[1])))
