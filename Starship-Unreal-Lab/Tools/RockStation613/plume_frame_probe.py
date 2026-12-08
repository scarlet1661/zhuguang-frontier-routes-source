"""Measure writes and inspect real MID values in one private Shipping client."""
import json
import sys
from pathlib import Path

from beacon_distance671 import build, lab
from hangar709_motion import once

out=lab/'Automation/Evidence/PlumeFrame711'
key='WayfarerRuntime/Private/WayfarerDrivePlumes330.inl'
source=lab/'Plugins/WayfarerRuntime/Source'/key


def prepare():
    sys.path.insert(0,str(lab/'Tools'))
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    out.mkdir(exist_ok=True)
    body=source.read_text('utf8')
    body=once(body,'if(PlumeMeshes.Num()!=4)return;', 'if(PlumeMeshes.Num()!=4)return;\n    static int64 FrameParamWrites=0;')
    body=once(body,'PlumeMaterials[I*2+J]->SetScalarParameterValue(TEXT("Frame"),',
              '(++FrameParamWrites,PlumeMaterials[I*2+J].Get())->SetScalarParameterValue(TEXT("Frame"),')
    probe=Path(__file__).with_suffix('.inl').read_text('utf8')
    body=once(body,'        Output[I]=O;\n    }\n}', '        Output[I]=O;\n    }\n'+probe+'\n}')
    instrumented=out/source.name
    instrumented.write_text('#include "Misc/CommandLine.h"\n#include "Misc/FileHelper.h"\n#include "Misc/Paths.h"\n'+body,encoding='utf8')
    benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(),out/'authorization.json',0)
    with reserve('build'):
        build(out,701,isolated_sources={key:instrumented})
    record=json.loads((out/'build.json').read_bytes())
    record.update(ordinarySources=False,testOnly=True,desktopEligible=False)
    (out/'build.json').write_text(json.dumps(record,indent=2),'utf8')


def run():
    from candidate_review import game, observe_stop_request
    observe_stop_request()
    record=game.read(out/'build.json')
    assert record['testOnly'] and game.digest(out/source.name)==record['sourceHashes'][key]
    binary=out/record['binary']
    assert game.digest(binary)==record['sha256']
    folder=out/'client'
    game.capture('Canopy657',folder=folder,binary=binary,base_version=701,base_content_only=True,
                 seed=lab/'Automation/Evidence/Hangar709/720-run2/crew-seed.json')
    result=game.read(folder/'plume-frames.json')
    print(result)
    assert result['passed'], result


if __name__=='__main__':
    {'build':prepare,'run':run}[sys.argv[1]]()
