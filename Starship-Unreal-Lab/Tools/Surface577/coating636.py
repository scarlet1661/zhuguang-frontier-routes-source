"""Build an isolated camera observer and mount one private front windshield material."""
import os
import sys
from pathlib import Path
from diagnose import L,read,write,ref,sha
sys.path.insert(0,str(L/'Tools/Cabin606'))
import probe
sys.path.insert(0,str(L/'Tools/RockStation613'))
from candidate_review import game,observe_stop_request
from Workflow.resource_budget import reserve
from Workflow import plan

out=L/'Automation/Evidence/Canopy636'
normal=out.parent/'Mouth624/normal/static.json'
seed=out.parent/'Crew368/shipping/720/crew368-state-107.json'
native=Path(__file__).with_name('coating636_asset.py')
observer=Path(__file__).with_suffix('.inl')
instance='/Game/Wayfarer/Canopy636/MI_FrontPane'
parent='/Game/Wayfarer/Canopy636/M_FrontPane'
def identity():
    return dict(base=ref(normal),seed=ref(seed),observer=ref(observer),nativeScript=ref(native),
        projection=ref(out/'projection.json'),task='MAIN636',testOnly=True)

def build():
    from Patrol334 import flight_audit
    p=plan.create([Path(__file__),native,observer,Path(probe.__file__)],task='MAIN636',test_only=True,
        impacts=['visual','audit'],surfaces=2,scope_review='Same exposure, exterior appearance and seated view; one front pane in an isolated profile.')
    write(out/'plan.json',p);write(out/'inputs.json',identity())
    flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
    flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),marker='canopy636 private optical coating')

def stage():
    game.guard.idle(game.host)
    for phase in ('stage','reopen'):
        if (out/(phase+'.json')).exists():continue
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(native),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,WF636_LAB=str(L),WF636_PHASE=phase,WAYFARER_COMMANDLET='1'))
    assert read(out/'stage.json')==read(out/'reopen.json')
    write(out/'asset.json',dict(asset=instance))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(instance[6:]),'Canopy636Cook',assembly=read(L/'Content/World428/Data/assembly.json'),extra_assets=[parent])

def validate(report):
    assert report['passed'] and not any(report[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=report['presentationMetrics']
    assert m['passed'] and m['restored'] and m['testOnly'] and len(m['samples'])==4
    for i in (0,2):
        a,b=m['samples'][i:i+2]
        assert all(a[k]==b[k] for k in ('eye','rotation','fov','exposure','external'))
        assert a['external']==(i==0) and a['material'].endswith('.MI_mat_0193') and b['material']==instance+'.MI_FrontPane'

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='capture':probe.capture(out,normal,identity,validate,'MAIN636',bundle=out/'bundle',seed=seed)
