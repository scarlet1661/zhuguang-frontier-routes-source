"""Ordinary MAIN421: existing title-resume and two representative views, synthetic save."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Exterior421/normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core

def seed():
    p=LAB/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
    assert core.sha(p)=='f62970ae4326a6cc44b269447cfc0023ac45c5f8d8e8c1f35b208b53476c5d4a'
    return p

def run(height):
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    core.OUT=OUT.parent/'terminal';core.SHOTS={127:['starboard-oblique','starboard-rear']};core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    native=core.read(core.OUT/f'shipping/{height}/phase-127.json')['presentationMetrics']
    assert all(native[k] for k in ['passed','normalEntry','visualBindings','sessionUnchanged','invalidPairRejected'])
    receipt=dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
                 normalEntry=True,visualBindings=True,sessionUnchanged=True,invalidPairRejected=True,
                 sourceHashes=core.read(OUT/'static.json')['sourceHashes'])
    core.write(OUT/f'exterior{height}.json',receipt)
    return dict(passed=True,height=height,images=2)

if __name__=='__main__':
    assert sys.argv[1] in ['720','1080'];print(run(int(sys.argv[1])))
