"""Run one bounded berth study on the installed MAIN624 voyage under native exposure."""
import os
import sys
from pathlib import Path
from candidate_review import game,observe_stop_request
from Workflow.resource_budget import reserve
from desktop_capture import metrics
from mouth624_review import same_view

study=game.lab/'Automation/Evidence/BinBridge637'
ends_only='--ends' in sys.argv
out=study/'ends' if ends_only else study
base=study.parent/'Mouth624'
def prepare():
    out.mkdir(exist_ok=True)
    src=game.lab/'Content/World428/Data/assembly.json'
    assert game.digest(src)==game.read(study/'study.json')['assemblySHA']
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        game.guard.idle(game.host)
        script=Path(__file__).with_name('bin_bridge_asset.py')
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,WF637_LAB=str(game.lab),WF637_PHASE=phase,WF637_FINISH='ends' if ends_only else 'initial',WAYFARER_COMMANDLET='1'))
    info=game.read(out/'reopen.json')
    assert info==game.read(out/'create.json') and info['objSHA']==game.digest(study/'ore-bin-bridge.obj')
    if ends_only:
        assert info['boundsCm']==game.read(study/'reopen.json')['boundsCm'] and info['counts'][2]==48
    game.write(out/'asset.json',info)
    table=game.read(src)
    table['pieces'].append(dict(id='belt_mine/bridge637',site='belt_mine',asset=info['asset'],forcedLod=1,scale=1,
        locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=info['boundsCm']))
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(info['asset'][6:]),'BinBridge637EndsCook' if ends_only else 'BinBridge637Cook',assembly=table)
    assert game.read(out/'bundle/assembly.json')==table

def fly(h):
    folder=out/'shipping'/str(h)
    binary=Path(game.read(base/'normal/static.json')['exe'])
    assert game.digest(binary)==game.read(base/'desktop-installation.json')['executableSha256']
    game.capture('Cavern615',binary=binary,folder=folder,bundle_dir=out/'bundle',height=h,base_version=624)
    route=game.read(folder/'phase-108.json')['presentationMetrics']
    metrics(route)
    prior=base/f'terminal/shipping/{h}'
    frames=[]
    for a,b in zip(game.read(prior/'phase-108.json')['presentationMetrics']['samples'],route['samples'],strict=True):
        same_view(a,b)
        photo=folder/b['file']
        assert game.digest(photo)==game.read(folder/'captures.json')['images'][photo.name]
        frames.append(dict(file=photo.name,sha=game.digest(photo),baseline=game.digest(prior/photo.name)))
    game.write(folder/'comparison.json',dict(samePoseAndExposure=True,manualResume=True,exeSHA=game.digest(binary),frames=frames))

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':prepare()
    else:fly(int(sys.argv[1]))
