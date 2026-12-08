"""Ordinary, isolated-profile voyage to the released cavern, then back via manual handoff."""
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools'))
from Session370 import capture as runner

states=('approach-far','approach-near','berth-wide')
out=lab/'Automation/Evidence/Cavern615'
normal=out/'normal'

def metrics(route):
    assert route['passed'] and route['normalEntry'] and route['photoSurface']
    assert route['arrived'] and route['outboundStarted'] and route['manualAndResume']
    assert route['reason']=='returned to hub'
    assert [s['file'] for s in route['samples']]==[s+'.png' for s in states]
    assert all(s['exposure']=={'method':0,'min':1,'max':1,'bias':1} for s in route['samples'])
    assert all(s['fov']==52 for s in route['samples'])
    assert {t['outbound'] for t in route['track']}=={True,False}

def capture(height):
    assert height in (720,1080)
    runner.SHOTS={108:list(states)}
    runner.OUT=out/'terminal';runner.OUT.mkdir(exist_ok=True)
    runner.native_identity=lambda:lab/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
    result=runner.capture(height,normal=normal)
    assert result['passed'] and runner.accepted(runner.OUT/f'shipping/{height}',result['sha256'],height)
    path=runner.OUT/f'shipping/{height}'
    route=runner.read(path/'phase-108.json')['presentationMetrics']
    metrics(route)
    runner.write(normal/f'client{height}.json',dict(result,output=str(path),resolution=[height*16//9,height],
        normalEntry=route['normalEntry'],manualAndResume=route['manualAndResume'],returnedToHub=True))

if __name__=='__main__':capture(int(sys.argv[1]))
