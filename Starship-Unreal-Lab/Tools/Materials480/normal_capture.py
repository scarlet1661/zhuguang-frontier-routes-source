"""Two ordinary P7 whole-ship views; reuse the isolated door comparison."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Materials480';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
SHOTS={108:['exterior-front','exterior-rear']}
def run(height):
 core.OUT=E/'terminal-r1';core.SHOTS=SHOTS
 core.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
 r=core.capture(height,normal=O)
 if r.get('deferred'):return r
 p=core.read(core.OUT/f'shipping/{height}/phase-108.json')['presentationMetrics']
 assert p['passed'] and p['normalEntry'] and p['installedAssets'] and p['meshSwaps']==0
 core.write(O/f'materials{height}.json',dict(r,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),normalEntry=True,installedAssets=True))
 return dict(passed=True,height=height,pictures=2)
if __name__=='__main__':print(run(int(sys.argv[1])))
