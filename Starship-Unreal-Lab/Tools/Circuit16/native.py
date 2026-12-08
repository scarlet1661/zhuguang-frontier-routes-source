"""Import, reopen and cook only the two K01 circuit 16 labels."""
from pathlib import Path
import sys, os, shutil
lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools/CabinetType726'))
import review
out=review.out=lab/'Automation/Evidence/Circuit16'
host=review.host=lab/'Automation/Work/Circuit16Host'
review.rows={review.stem+s+'16':'PWR_16' for s in 'LR'}
def run():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    original=lab/'Automation/Work/CabinetType726Host'
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        dest=host/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(original/rel,dest)
    import re
    queue=[review.ink]
    seen=set()
    while queue:
        name=queue.pop()
        if name in seen: continue
        seen.add(name)
        rel=Path('Content')/(name[6:]+'.uasset')
        dest=host/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(original/rel,dest)
        queue.extend(n.decode() for n in re.findall(rb'/Game/[a-zA-Z0-9_/]+',dest.read_bytes()))
    game.host,game.project=host,str(host/'HostProject.uproject')
    for phase in ('import','reopen'):
        if not (out/(phase+'.json')).is_file():
            with reserve('texture'):
                game.guard.idle(host)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],
                              host,phase,out,dict(os.environ,WF_CIRCUIT16=phase,WAYFARER_COMMANDLET='1'))
    before=game.read(out.parent/'CabinetType726/reopen.json')
    assert game.read(out/'import.json')==game.read(out/'reopen.json')=={k:before[k] for k in review.rows}
    left,right=review.rows
    game.write(out/'asset.json',dict(asset=left,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(left[6:]),'Circuit16Cook',extra_assets=[right],assets_only=True,container_name='zzCircuit16_13_P')

if os.environ.get('WF_CIRCUIT16'):
    review.editor(os.environ['WF_CIRCUIT16'])
elif __name__=='__main__':
    run()
