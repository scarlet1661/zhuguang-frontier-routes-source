import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Pursuit404';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={124:['pursuit-cockpit','pursuit-exterior','pursuit-save-failed']}
def seed():
    pin=core.read(LAB/'Automation/Evidence/Pursuit403/native-current.json')
    p=Path(pin['folder'])/'campaign-mid.json'
    assert core.read(Path(pin['folder'])/'journey.json')['passed']
    assert core.read(p)['voyage']['interception']['rules']==3
    return p
def main(h):
    ctypes.windll.kernel32.SetErrorMode(0x8003);core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
    r=core.capture(h,normal=OUT)
    if r.get('deferred'):print(r);return
    p=core.read(core.OUT/f'shipping/{h}/phase-124.json')['presentationMetrics']
    assert p['passed'] and p['controlsAndHolds'] and p['focusedNative']['passed']
    core.write(OUT/f'pursuit{h}.json',dict(r,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),normalEntry=p['normalEntry'],controlsAndHolds=True))
    print(dict(passed=True,height=h,pictures=3))
if __name__=='__main__':
    assert sys.argv[1] in ('720','1080');main(int(sys.argv[1]))
