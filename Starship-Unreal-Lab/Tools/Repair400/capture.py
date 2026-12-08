"""MAIN400 ordinary client: existing F3 damage view and read-only yard previews."""
import ctypes,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Repair400';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={118:['repair-yard-only','yard-preview','yard-preview-expired']}

def seed():
    pin=core.read(E/'native-current.json');run=Path(pin['folder'])
    assert pin['sources']==core.sources() and core.read(run/'journey.json')['passed']
    return run/'shipping-seed.json'

def configure():
    core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed

def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);configure()
    r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(json.dumps(r));return
    p=core.read(core.OUT/f'shipping/{h}/phase-118.json')['presentationMetrics']
    assert p['passed'] and p['previewReadOnly'] and p['normalEntry']
    core.write(OUT/f'repair{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),normalEntry=True,previewReadOnly=True))
    print(dict(passed=True,height=h,pictures=3))

if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
