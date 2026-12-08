"""Same short normal flight; camera uses the player's existing zoom-out binding."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Plume479';OUT=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
from Plume479.capture import SHOTS,seed
def run(height):
    core.OUT=E/'terminal-r1';core.SHOTS=SHOTS;core.native_identity=seed
    r=core.capture(height,normal=OUT)
    if r.get('deferred'):return r
    p=core.read(core.OUT/f'shipping/{height}/phase-108.json')['presentationMetrics']
    assert p['passed'] and p['normalEntry'] and p['actualNavigationOutput'] and p['pauseResume']
    core.write(OUT/f'plume{height}.json',dict(r,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=True,actualNavigationOutput=True,pauseResume=True))
    return dict(passed=True,height=height,pictures=2)
if __name__=='__main__':print(run(int(sys.argv[1])))
