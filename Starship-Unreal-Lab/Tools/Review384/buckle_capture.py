"""Review one tagged 1 U case using isolated sources and the MAIN723 cooked content."""
import hashlib
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
lab=here.parents[1]
sys.path[:0]=[str(lab/'Tools/UI298'),str(lab/'Tools/RockStation613')]
import release
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve


def run():
    observe_stop_request()
    out=lab/'Automation/Evidence/K01CargoBuckle'
    normal=lab/'Automation/Evidence/RobotDispatch723/normal-r1'
    expected=game.read(normal/'static.json')['sourceHashes'].copy()
    pins={k:lab/v for k,v in game.read(normal/'acceptance-plan.json')['options']['baseline_sources'].items()}
    root=lab/'Plugins/WayfarerRuntime/Source'
    for key,digest in expected.items():
        assert game.digest(pins.get(key,root/key))==digest,key
    src=out/'source'
    src.mkdir(exist_ok=True)
    for filename in ('WayfarerAssets382Audit.inl','WayfarerCargoPresentation.cpp','WayfarerClientHUD.cpp'):
        key='WayfarerRuntime/Private/'+filename
        code=pins.get(key,root/key).read_text(encoding='utf8')
        if filename.endswith('.inl'):
            marker='    if(!ActionsDone){'
            assert code.count(marker)==1
            code=code.split(marker)[0]+(here/'buckle_audit.inl').read_text(encoding='utf8')
        elif filename=='WayfarerCargoPresentation.cpp':
            marker='WFCargoLabelPresentation::Add(Case,Parent);'
            assert code.count(marker)==1
            code=code.replace(marker,(here/'buckle_visual.inl').read_text(encoding='utf8')+'\n'+marker)
            marker='R+=TEXT("|")+C.Kind'
            assert code.count(marker)==1
            code=code.replace(marker,'R+=C.Code+TEXT("|")+C.Kind')
        else:
            headers='#include "WayfarerWorldReference.h"\n#include "WayfarerClientHUD.h"'
            assert code.startswith(headers)
            code=code.replace(headers,'#include "WayfarerClientHUD.h"\n#include "WayfarerWorldReference.h"',1)
        pins[key]=src/filename
        pins[key].write_bytes(code.encode('utf8'))
        expected[key]=game.digest(pins[key])
    tag=hashlib.sha256(repr(sorted(expected.items())).encode()).hexdigest()[:12]
    folder=out/tag
    if not (folder/'build.json').exists():
        with reserve('build'):
            build(folder,723,isolated_sources=pins)
    proof=game.read(folder/'build.json')
    exe=folder/proof['binary']
    assert proof['hostRestored'] and proof['sourceHashes']==expected and game.digest(exe)==proof['sha256']
    for height in (720,1080):
        target=folder/str(height)
        if not (target/'captures.json').exists():
            game.capture('CargoBuckle',binary=exe,folder=target,bundle_dir=out/'bundle',height=height,base_version=723,
                         seed=lab/'Automation/Evidence/Review384/terminal/shipping/720/crew-seed.json',fixed_step=True)
        receipt=game.read(target/'captures.json')
        assert receipt['clientSha256']==proof['sha256']
        assert all(game.digest(target/k)==v for k,v in receipt['images'].items())
        samples=receipt['samples']
        for a,b in [(samples[0],samples[1]),(samples[2],samples[3])]:
            assert all(a[k]==b[k] for k in ('cameraLocal','rotation','fov','labels'))
            assert (a['sampleCount'],b['sampleCount'])==(0,1)
    print(folder)


if __name__=='__main__':
    run()
