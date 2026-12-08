"""Run the two original observers on a clone of MAIN724 with one private cabinet bundle."""
import json, sys, hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
lab=here.parents[1]
sys.path[:0]=[str(lab/'Tools/UI298'),str(lab/'Tools/RockStation613')]
import release
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve
out=lab/'Automation/Evidence/Distribution725'
normal=lab/'Automation/Evidence/MotherRock724/normal'
sources=lab/'Plugins/WayfarerRuntime/Source'
observe_stop_request()
expected=game.read(normal/'static.json')['sourceHashes'].copy()
pins={k:lab/v for k,v in game.read(normal/'acceptance-plan.json')['options']['baseline_sources'].items()}
for name,wanted in expected.items():
    assert game.digest(pins.get(name,sources/name))==wanted,name
staged=out/'source'
staged.mkdir(exist_ok=True)
def change(name,alter):
    key='WayfarerRuntime/Private/'+name
    code=pins.get(key,sources/key).read_text(encoding='utf8')
    dst=staged/name
    dst.write_bytes(alter(code).encode('utf8'))
    pins[key]=dst
    expected[key]=game.digest(dst)
def insert(code,key,extra):
    assert code.count(key)==1,key
    return code.replace(key,extra+key)
change('WayfarerWorkbay594.h',lambda s:s.rstrip()[:-1]+(here/'cabinet.h').read_text('utf8')+'\n}\n')
change('WayfarerCabinPresentation.cpp',lambda s:s.replace('WFWorkbay594::Configure(GetWorld());','if(WFWorkbay594::Configure(GetWorld())) WFWorkbay594::SetDistributionCabinet(GetWorld(),true);'))
change('WayfarerAssets382Audit.inl',lambda s:insert(s,'    if(!ActionsDone){',(here/'observer.inl').read_text('utf8')+'\n'))
key='WayfarerRuntime/Private/WayfarerClientHUD.cpp'
first=pins.get(key,sources/key).read_text('utf8')
headers='#include "WayfarerWorldReference.h"\n#include "WayfarerClientHUD.h"'
if first.startswith(headers):
    change('WayfarerClientHUD.cpp',lambda s:s.replace(headers,'#include "WayfarerClientHUD.h"\n#include "WayfarerWorldReference.h"',1))
tag=hashlib.sha256(repr(sorted(expected.items())).encode()).hexdigest()[:12]
destination=out/tag
if not (destination/'build.json').exists():
    with reserve('build'): build(destination,724,isolated_sources=pins)
proof=game.read(destination/'build.json')
exe=destination/proof['binary']
assert proof['sourceHashes']==expected and proof['hostRestored'] and game.digest(exe)==proof['sha256']
if 'build' not in sys.argv:
    assert (out/'bundle/files.json').exists()
    for h in (720,1080):
        target=destination/str(h)
        if not (target/'captures.json').exists():
            game.capture('Cabinet725',binary=exe,bundle_dir=out/'bundle',height=h,folder=target,base_version=724,
                         seed=lab/'Automation/Evidence/Review384/terminal/shipping/720/crew-seed.json',fixed_step=True)
        receipt=game.read(target/'captures.json')
        for a,b in (receipt['samples'][:2],receipt['samples'][2:]):
            assert all(a[k]==b[k] for k in ('cameraLocal','rotation','fov','labels'))
    print(destination)
