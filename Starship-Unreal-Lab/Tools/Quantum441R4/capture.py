"""Four meaningful frames per resolution, same ordinary client and continuous synthetic freight."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Quantum441';OUT=E/'normal-r4'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['quantum-cockpit','quantum-braking'],126:['quantum-chain-exterior'],127:['surface-quantum']}
def seed():
    report=core.read(LAB/'Automation/Evidence/Quantum439/native-current.json');assert report['passed'] and report['hostRestored']
    provenance=core.read(Path(report['journeyFolder'])/'seed-provenance.json');path=Path(provenance['path']);assert core.sha(path)==provenance['sha256'];return path
def run(height):
    core.OUT=E/'terminal-r4';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    rows=[core.read(core.OUT/f'shipping/{height}/phase-{n}.json')['presentationMetrics'] for n in SHOTS]
    assert all(r['passed'] and r['normalEntry'] and r['transactionRecovery'] and r['flightHandoff'] and r['realHullSweeps'] for r in rows)
    assert rows[0]['finalState']==rows[1]['loadedState'] and rows[1]['finalState']==rows[2]['loadedState']
    core.write(OUT/f'rapid{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,realHullSweeps=True,
        departureTimings=[t for r in rows for t in r['timings']]))
    return dict(passed=True,height=height,pictures=4)
if __name__=='__main__':print(run(int(sys.argv[1])))
