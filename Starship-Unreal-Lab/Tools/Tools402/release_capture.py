"""Fixed MAIN402 ordinary client. No OS input or personal saves."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Tools402';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
from Tools402.capture import native_identity
SHOTS={121:['tools-closed','tools-open','tools-passage']}
def configure():
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=native_identity
def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);configure();r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(r);return
    m=core.read(core.OUT/f'shipping/{h}/phase-121.json')['presentationMetrics']
    assert m['passed'] and m['placementPassed'] and m['robotReady'] and m['robotReturned']
    assert m['normalEntry'] and m['flightHandoff'] and m['noSaveWrites']
    core.write(OUT/f'tools{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),
        normalEntry=m['normalEntry'],placementPassed=m['placementPassed'],flightHandoff=m['flightHandoff'],
        noSaveWrites=m['noSaveWrites'],minimumPlayerGapCm=m['minimumPlayerCapsuleGapCm'],
        robotReturned=m['robotReturned'],minimumRobotBoundsGapCm=m['minimumRobotBoundsGapCm'],manualHelmTest=False))
    print(dict(passed=True,height=h,pictures=3,playerGap=m['minimumPlayerCapsuleGapCm']))
if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
