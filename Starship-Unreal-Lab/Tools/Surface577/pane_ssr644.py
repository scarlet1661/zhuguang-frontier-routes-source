"""Isolated wall-toggle and seated visibility comparison, with only the front pane opted into SSR."""
import os
from pathlib import Path
import sys

from diagnose import L, read, ref, write
sys.path.insert(0,str(L/'Tools/Cabin606'))
import probe
sys.path.insert(0,str(L/'Tools/RockStation613'))
from candidate_review import game, observe_stop_request
from Patrol334 import flight_audit
from Workflow import plan
from Workflow.resource_budget import reserve

out = L/'Automation/Evidence/Canopy644'
static = out.parent/'BerthContact641/normal/static.json'
table = read(static.parent/'packaged-world/review.json')['actual']
seed = out.parent/'Crew368/shipping/720/crew368-state-107.json'
asset = Path(__file__).with_name('pane_ssr644_asset.py')
observer = Path(__file__).with_suffix('.inl')
instance = '/Game/Wayfarer/Canopy644/MI_FrontPane'


def identity():
    return dict(base=ref(static),seed=ref(seed),native=ref(asset),observer=ref(observer),
                geometry=ref(out/'source-visibility.json'),assembly=table,testOnly=True)


def build():
    write(out/'plan.json',plan.create([Path(__file__),asset,observer],task='MAIN644',test_only=True,
        impacts=['audit','visual'],surfaces=2,scope_review='Isolated windshield SSR; calibrated wall and seated view.'))
    write(out/'inputs.json',identity())
    flight_audit.OUT = out/'build'
    flight_audit.OUT.mkdir(exist_ok=True)
    flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),
        marker='canopy644 local translucent SSR')


def stage():
    game.guard.idle(game.host)
    for phase in ('stage','reopen'):
        if (out/(phase+'.json')).exists():
            continue
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(asset),*game.guard.FLAGS],game.host,phase,out,
                dict(os.environ,WF644_PHASE=phase,WF644_LAB=str(L),WAYFARER_COMMANDLET='1'))
        assert (out/(phase+'.json')).is_file()
    assert read(out/'stage.json')==read(out/'reopen.json') and table==ref(Path(table['path']))
    write(out/'asset.json',dict(asset=instance))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(instance[6:]),'Canopy644Cook',assembly=read(Path(table['path'])),
                    extra_assets=['/Game/Wayfarer/Canopy644/M_FrontPane'])


def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    metrics = result['presentationMetrics']
    rows = metrics['samples']
    assert metrics['restored'] and metrics['passed'] and len(rows)==6
    assert [r['wallVisible'] for r in rows] == [True,True,False,True,True,True]
    assert [r['external'] for r in rows] == [True]*4+[False]*2
    for i,r in enumerate(rows):
        assert r['material'].endswith('.MI_mat_0193') if i in (0,4) else r['material']==instance+'.MI_FrontPane'
        assert all(r[k]==rows[0 if i<4 else 4][k] for k in ('eye','rotation','fov','exposure'))


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action=='build':
        build()
    elif action=='stage':
        stage()
    elif action=='capture':
        probe.capture(out,static,identity,validate,'MAIN644',bundle=out/'bundle',seed=seed,height=int(sys.argv[2]))
    else:
        raise ValueError(action)
