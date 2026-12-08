"""Necessary views only, guarded ordinary client; no personal data or OS input."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Interstellar494';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
from Interstellar492.capture import SHOTS as ORIGINAL

def shots(h):return ORIGINAL if h==1080 else {p:ORIGINAL[p] for p in (126,127)}
def seed(h):
 if h==720:return E/'outbound-seed.json'
 r=core.read(L/'Automation/Evidence/Interstellar488/native-current.json');assert r['passed']
 return Path(r['folder'])/'before-manufacture.json'
def run(height):
 core.OUT=E/'terminal';core.SHOTS=shots(height);core.native_identity=lambda:seed(height)
 result=core.capture(height,normal=O)
 if result.get('deferred'):return result
 rows=[core.read(core.OUT/f'shipping/{height}/phase-{p}.json')['presentationMetrics'] for p in core.SHOTS]
 assert all(x['passed'] and x['normalEntry'] and x['transactionRecovery'] and x['flightHandoff'] for x in rows)
 assert all(a['finalState']==b['loadedState'] for a,b in zip(rows,rows[1:]))
 core.write(O/f'journey{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
 return dict(passed=True,height=height,pictures=sum(map(len,core.SHOTS.values())))
def lift(height):
 core.OUT=E/'terminal-lift';core.SHOTS={108:['lift-deck-installed']}
 import importlib.util
 p=L/'Tools/Lift484/capture.py';spec=importlib.util.spec_from_file_location('old_lift_seed',p);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
 core.native_identity=c.native_identity
 result=core.capture(height,normal=O)
 if result.get('deferred'):return result
 m=core.read(core.OUT/f'shipping/{height}/phase-108.json')['presentationMetrics']
 assert m['passed'] and m['normalEntry'] and m['installedAssets'] and m['meshSwaps']==0
 core.write(O/f'lift{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),normalEntry=True,installedAssets=True))
 return dict(passed=True,height=height,pictures=1)
if __name__=='__main__':
 if sys.argv[1]=='gate':core.OUT=E;print(core.gate()[1])
 elif sys.argv[1]=='lift':print(lift(int(sys.argv[2])))
 else:print(run(int(sys.argv[1])))
