"""Six representative views per resolution, one ordinary client and synthetic campaign."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464';OUT=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
SHOTS={125:['c03-fleet','c03-exterior','c03-cockpit','c03-cabinet','c03-deck'],126:['c03-surface-arrival'],127:[]}
def seed():return L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
def run(height):
 core.OUT=E/'terminal-r2';core.SHOTS=SHOTS;core.native_identity=seed
 r=core.capture(height,normal=OUT)
 if r.get('deferred'):return r
 rows=[core.read(core.OUT/f'shipping/{height}/phase-{n}.json')['presentationMetrics'] for n in SHOTS]
 assert all(x['passed'] and x['normalEntry'] and x['transactionRecovery'] and x['flightHandoff'] for x in rows)
 assert rows[0]['finalState']==rows[1]['loadedState'] and rows[1]['finalState']==rows[2]['loadedState']
 assert rows[1]['crossProcessFreight'] and rows[2]['crossProcessFreight']
 core.write(OUT/f'vessel{height}.json',dict(r,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
  normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
 return dict(passed=True,height=height,pictures=6)
if __name__=='__main__':print(run(int(sys.argv[1])))
