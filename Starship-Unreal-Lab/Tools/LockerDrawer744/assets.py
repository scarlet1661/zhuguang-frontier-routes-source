"""Cook the selected drawer without touching installed content or the player profile."""
import os
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
from PumpFlanges742.review import dependencies
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

from revision import CONTAINER, KEY, OUT, ROOT, WORKTOP
HOST=LAB/'Automation/Work'/(KEY+'Host')


def prepare():
    observe_stop_request()
    template=game.host
    spec=game.read(OUT/'geometry.json')
    if (OUT/'bundle/files.json').exists():
        return
    for rel in ('HostProject.uproject','Config/DefaultEngine.ini','Config/DefaultGame.ini'):
        dest=HOST/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists(): shutil.copy2(template/rel,dest)
        assert game.digest(dest)==game.digest(template/rel)
    inputs=dependencies(['mat_0250'])
    if WORKTOP:
        installed=game.read(OUT.parent/'LockerDrawer744/native-assets.json')
        inputs.update({k:v for k,v in installed.items() if '/Materials/MI_C02Drawer_' in k})
    for rel,digest in inputs.items():
        dest=HOST/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists(): shutil.copy2(LAB/rel,dest)
        assert game.digest(dest)==digest
    game.host,game.project=HOST,str(HOST/'HostProject.uproject')
    for phase in ('import','reopen'):
        if (OUT/(phase+'.json')).exists(): continue
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
              '-script='+str(Path(__file__).with_name('native.py')),*game.guard.FLAGS]
        label=phase
        retry=1
        while (OUT/(label+'.log')).exists():
            retry+=1
            label=phase+'-'+str(retry)
        with reserve('texture'):
            game.run_tool(args,HOST,label,OUT,dict(os.environ,WF_DRAWER_LAB=str(LAB),WF_DRAWER_KEY=KEY,WF_DRAWER_PHASE=phase,WAYFARER_COMMANDLET='1'))
        assert (OUT/(phase+'.json')).is_file(),label
    assert game.read(OUT/'import.json')==game.read(OUT/'reopen.json')
    objects=[ROOT+'/'+n for n in spec['meshes']]
    if not WORKTOP:
        objects += [ROOT+'/Materials/MI_C02Drawer_'+s for s in spec['materials']]
    paths={}
    for asset in objects:
        rel=Path('Content',asset[6:]+'.uasset')
        dest=OUT/'native'/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(HOST/rel,dest)
        paths[rel.as_posix()]=game.digest(dest)
    game.write(OUT/'native-assets.json',paths)
    game.write(OUT/'asset.json',dict(asset=objects[0],cookSinglePackageNoRefs=True))
    game.bundle(OUT,Path(objects[0][6:]),KEY+'Cook',assets_only=True,
                extra_assets=objects[1:],container_name=CONTAINER)


if __name__=='__main__':
    prepare()
