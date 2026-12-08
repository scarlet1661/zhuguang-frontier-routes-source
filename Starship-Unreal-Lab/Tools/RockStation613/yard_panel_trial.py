"""Cook a temporary mesh substitution in the isolated editor, restore it, then compare in the released client."""
import os
from pathlib import Path
import sys

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

lab=game.lab
out=lab/'Automation/Evidence/YardStacks702'
prior=out.parent/'YardBoom701'
normal=prior/'normal-r2'
relative=Path('World428/Reuse701/SM_W11_BeltYard_StorageYard_Truss701')


def prepare():
    stock=game.read(prior/'admission.json')
    trial=game.read(out/'panel-study.json')
    assert trial['sourceSHA']==stock['fbxSHA']
    assert trial['slotsUsed']==[2,3] and trial['total']==1036
    stock.update(fbx=trial['candidate'],fbxSHA=trial['sha256'],counts=[516,216,152,152])
    game.write(out/'admission.json',stock)
    hostmesh=game.host/'Content'/relative.with_suffix('.uasset')
    source=lab/'Content'/relative.with_suffix('.uasset')
    fixed=game.read(prior/'import-asset.json')['sha256']
    backup=out/'host-before.uasset'
    saved=out/'panel-isolated.uasset'
    assert game.digest(source)==fixed and game.host!=lab
    assert hostmesh.resolve().is_relative_to((lab/'Automation/Work/Release382Assets/Content').resolve())
    game.guard.idle(game.host)
    with reserve('texture'):
        if backup.exists():
            raise RuntimeError(f'An earlier trial left its recovery file at {backup}; inspect before reuse.')
        assert game.digest(hostmesh)==fixed and not saved.exists()
        os.rename(hostmesh,backup)
        try:
            for phase in ('import','reopen'):
                cmd=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                     '-script='+str(Path(__file__).with_name('crew_module_asset.py')),*game.guard.FLAGS]
                env=dict(os.environ,WF_CREW617_OUT=str(out),WF_CAVERN613_LAB=str(lab),WF_CREW617_PHASE=phase,
                         WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
                game.run_tool(cmd,game.host,phase,out,env)
            info=game.read(out/'reopen.json')
            assert info==game.read(out/'import.json') and info['counts']==stock['counts'] and not info['collisionSectionsEnabled']
            assert game.digest(hostmesh)==game.read(out/'import-asset.json')['sha256']
            game.write(out/'asset.json',info)
            game.bundle(out,relative,'YardStack702Cook',assembly=game.read(lab/'Content/World428/Data/assembly.json'))
        finally:
            if hostmesh.exists():
                os.rename(hostmesh,saved)
            os.rename(backup,hostmesh)
            assert game.digest(hostmesh)==fixed and game.digest(source)==fixed


def capture(h):
    seed=out.parent/'Vessel459/native/20261111-155234-985967/snowowl.json'
    binary=Path(game.read(normal/'static.json')['exe'])
    assert game.digest(binary)==game.read(normal/'plan.json')['normalExecutableSHA']
    game.capture('YardBoom701',height=h,folder=out/'shipping'/str(h),bundle_dir=out/'bundle',binary=binary,seed=seed,base_version=701)


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':
        prepare()
    elif sys.argv[1] in ('720','1080'):
        capture(int(sys.argv[1]))
    else:
        raise SystemExit('prepare | 720 | 1080')
