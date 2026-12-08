"""Three images per resolution from the same ordinary cold voyage and two reopens."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold474';OUT=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
SHOTS={125:['limited-conventional-auto','manual-then-auto-resumed'],126:['arrival-settlement'],127:[]}
def seed():return L/'Automation/Evidence/Cold473/native/20261111-230735-232917/C03-standby-departure.json'
def run(height):
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
    r=core.capture(height,normal=OUT)
    if r.get('deferred'):return r
    rows=[core.read(core.OUT/f'shipping/{height}/phase-{p}.json')['presentationMetrics'] for p in SHOTS]
    assert all(x['passed'] and x['normalEntry'] and x['flightHandoff'] for x in rows)
    assert all(x['transactionRecovery'] and x['crossProcessFreight'] for x in rows[1:])
    assert rows[0]['finalState']==rows[1]['loadedState'] and rows[1]['finalState']==rows[2]['loadedState']
    core.write(OUT/f'cold{height}.json',dict(r,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
    return dict(passed=True,height=height,pictures=3)
if __name__=='__main__':print(run(int(sys.argv[1])))
