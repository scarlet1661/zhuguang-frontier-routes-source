"""Build and exercise a one-shot, box-projected hangar reflection on a private front-pane overlay."""
import os
import sys
from pathlib import Path
from pane_wall642 import L, flight_audit, probe, read, ref, seed, write
sys.path.insert(0,str(L/'Tools/RockStation613'))
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out=L/'Automation/Evidence/Canopy657'
normal=out.parent/'Tank650/normal/static.json'
table=read(normal.parent/'packaged-world/review.json')['actual']
material='/Game/Wayfarer/Canopy657/M_HavenLocalReflection'
asset=Path(__file__).with_name('canopy_local657_asset.py')
cpp=Path(__file__).with_suffix('.inl')
marker='canopy657 one-shot reflection'

def check_cook():
    log=(out/'bundle/cook.log').read_text('utf-8',errors='replace')
    assert 'Default Material will be used in game' not in log and "doesn't have a valid ShaderMap" not in log

def stage():
    game.guard.idle(game.host)
    for phase in ('stage','reopen'):
        if not (out/(phase+'.json')).exists():
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(asset),*game.guard.FLAGS],game.host,phase,out,
                    dict(os.environ,WF657_LAB=str(L),WF657_PHASE=phase,WAYFARER_COMMANDLET='1'))
    assert read(out/'stage.json')==read(out/'reopen.json')
    assert read(out/'stage.json')['asset']==material and ref(Path(table['path']))==table
    write(out/'asset.json',dict(asset=material))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(material[6:]),'Canopy657Cook',assembly=read(Path(table['path'])))
    check_cook()


def identity():
    return dict(normal=ref(normal),materialSource=ref(asset),observer=ref(cpp),runner=ref(Path(__file__)),
                seed=ref(seed),orbit=ref(out.parent/'Canopy656/next-orbit.json'),task='MAIN657',testOnly=True)


def edit(name,raw):
    if name=='WayfarerPackageAudit.cpp':
        key=b'#include "WayfarerPackageAudit.h"'
        assert raw.count(key)==1
        return raw.replace(key,key+b'\n#include "Components/SceneCaptureComponentCube.h"\n#include "Engine/TextureRenderTargetCube.h"\n#include "ImageUtils.h"\n#include "TextureResource.h"')
    return cpp.read_bytes()


def validate(data):
    assert data['passed'] and not any(data[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
    m=data['presentationMetrics']
    assert m['restored'] and m['captures']==1
    rows=m['samples']
    assert [r['overlay'] for r in rows]==[False,True]*3 and all(r['stockGlass'] for r in rows)
    for a,b in zip(rows[::2],rows[1::2]):
        assert all(a[k]==b[k] for k in ('eye','rotation','fov','exposure','external'))


if __name__=='__main__':
    observe_stop_request()
    out.mkdir(exist_ok=True)
    cmd=sys.argv[1]
    if cmd=='stage':
        stage()
    elif cmd=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker=marker)
    elif cmd=='capture':
        check_cook()
        probe.capture(out,normal,identity,validate,'MAIN657',bundle=out/'bundle',seed=seed,height=int(sys.argv[2]))
    else:
        raise ValueError(cmd)
