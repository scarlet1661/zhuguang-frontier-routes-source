"""Exercise the compiled door logic on real components in a disposable Shipping fixture."""
from pathlib import Path
import json
import hashlib
import sys

from beacon_distance671 import build, lab

base = lab/'Automation/Evidence/Hangar709'
out = base/'motion-probe'
name = 'WayfarerRuntime/Private/WayfarerWorld.cpp'
production = lab/'Plugins/WayfarerRuntime/Source'/name


def once(text, before, after):
    assert text.count(before)==1, before
    return text.replace(before, after)


def prepare():
    sys.path.insert(0,str(lab/'Tools'))
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    out.mkdir(exist_ok=True)
    stock=json.loads((base/'build.json').read_bytes())
    assert hashlib.sha256(production.read_bytes()).hexdigest()==stock['sourceHashes'][name]
    raw=production.read_text('utf8')
    raw=once(raw,'#include "WayfarerWorld.h"', '#include "WayfarerWorld.h"\n#include "Misc/FileHelper.h"\n#include "Misc/Paths.h"\n#include "Misc/CommandLine.h"')
    start=raw.index('void AWayfarerWorld::Advance(')
    prefix, method=raw[:start],raw[start:]
    method=once(method,'Node->SetRelativeLocation', '(++PoseWrites709,Node)->SetRelativeLocation')
    method=once(method,'Door->SetRelativeLocation', '(++PoseWrites709,Door)->SetRelativeLocation')
    probe=Path(__file__).with_suffix('.inl').read_text('utf8')
    method=once(method,'if(!Ready)return;', 'if(!Ready)return;\n'+probe)
    isolated=out/'WayfarerWorld.cpp'
    isolated.write_text(prefix+method,'utf8')
    if not (out/'build.json').exists():
        benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(),out/'authorization.json',0)
        with reserve('build'):
            build(out,701,isolated_sources={name:isolated})
    build_info=json.loads((out/'build.json').read_bytes())
    assert hashlib.sha256(isolated.read_bytes()).hexdigest()==build_info['sourceHashes'][name]
    # The common build helper defaults this field to true. This binary is a test fixture.
    build_info.update(ordinarySources=False,testOnly=True,desktopEligible=False)
    (out/'build.json').write_text(json.dumps(build_info,indent=2),'utf8')


def motion():
    from candidate_review import game, observe_stop_request
    observe_stop_request()
    build_info=game.read(out/'build.json')
    binary=out/build_info['binary']
    assert build_info['testOnly'] and game.digest(binary)==build_info['sha256']
    folder=out/'client'
    if not (folder/'phase-108.json').exists():
        game.capture('Canopy657',folder=folder,height=720,base_version=701,
                     seed=base/'720-run2/crew-seed.json',binary=binary,base_content_only=True)
    result=game.read(folder/'door-motion.json')
    phase=game.read(folder/'phase-108.json')
    assert phase['passed'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    assert result['passed'] and result['steadyFrames']==120 and result['steadyPositionWrites']==0,result
    print(result)


if __name__=='__main__':
    {'build':prepare,'run':motion}[sys.argv[1]]()
