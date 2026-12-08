"""Scoped ordinary-client preview/manufacturing journey, without OS input."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing448';OUT=E/'normal-r2'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['module-quote','module-save-failed'],126:['module-ready'],127:[]}
def seed():
    r=core.read(LAB/'Automation/Evidence/Specialization437/native-current.json');assert r['passed'] and r['hostRestored']
    return Path(r['journeyFolder'])/'before-fit.json'
def run(height):
    core.OUT=E/'terminal-r2';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    rows=[core.read(core.OUT/f'shipping/{height}/phase-{n}.json')['presentationMetrics'] for n in SHOTS]
    assert all(r['passed'] and r['normalEntry'] and r['transactionRecovery'] and r['flightHandoff'] for r in rows)
    assert rows[0]['finalState']==rows[1]['loadedState'] and rows[1]['finalState']==rows[2]['loadedState']
    core.write(OUT/f'manufacturing{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
    return dict(passed=True,height=height,pictures=3)
if __name__=='__main__':print(run(int(sys.argv[1])))
