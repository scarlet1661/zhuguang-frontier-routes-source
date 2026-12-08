"""Stage assets in the isolated editor, restore the host, and cook one review overlay."""
import contextlib
import os
import re
import shutil
import sys
from pathlib import Path
from assets import LAB, OUT, NAMES, FIRST_NAMES, relative, FIT

sys.path[:0]=[str(LAB/"Tools/UI298"),str(LAB/"Tools/RockStation613"),str(LAB/"Tools")]
import release
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

@contextlib.contextmanager
def stage(files):
    originals={}
    for rel in files:
        assert (game.host/rel).resolve().is_relative_to((game.host/"Content").resolve())
        originals[rel]=game.digest(LAB/rel)
    held={}
    try:
        for rel in originals:
            target=game.host/rel
            backup=OUT/"host-hold"/rel
            assert not backup.exists(),backup
            target.parent.mkdir(exist_ok=True,parents=True)
            if target.exists():
                backup.parent.mkdir(exist_ok=True,parents=True)
                os.replace(target,backup)
                held[rel]=backup
            else:
                held[rel]=None
            shutil.copy2(files[rel],target)
        yield
    finally:
        for rel,backup in reversed(list(held.items())):
            target=game.host/rel
            if backup: os.replace(backup,target)
            else: target.unlink(missing_ok=True)
        assert all(game.digest(LAB/r)==h for r,h in originals.items())

def dependencies(names):
    todo=list(names.values())
    files={}
    while todo:
        name=todo.pop()
        r=relative(name)
        src=LAB/r
        if r in files or not src.is_file(): continue
        files[r]=src
        todo.extend(x.decode() for x in set(re.findall(rb"/Game/[A-Za-z0-9_/-]+",src.read_bytes())) if x.decode()!=name)
    return files

def editor(phase):
    i=1
    while (OUT/f"{phase}-{i}.log").exists(): i+=1
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
          "-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
    env=dict(os.environ,WF_EXTERIOR_LAB=str(LAB),WF_EXTERIOR_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    with reserve("texture"): game.run_tool(args,game.host,f"{phase}-{i}",OUT,env)
    assert (OUT/(phase+".json")).exists(),phase

def run(action):
    OUT.mkdir(parents=True,exist_ok=True)
    observe_stop_request()
    game.guard.idle(game.host)
    combined=(FIRST_NAMES|NAMES) if FIT and action=="cook" else NAMES
    files=dependencies(combined)
    if FIT and action=="cook":
        previous=game.read(OUT.parent/"native-ready.json")
        for key,name in FIRST_NAMES.items():
            if key in NAMES:continue
            rel=relative(name)
            asset=OUT.parent/"native"/rel
            assert game.digest(asset)==previous[rel.as_posix()],key
            files[rel]=asset
    meshes=[relative(n) for n in NAMES.values()]
    assert set(meshes)<=files.keys()
    if action=="stock":
        with stage(files): editor("stock")
    elif action=="cook":
        with stage(files):
            if not (OUT/"native-ready.json").exists():
                editor("import")
                for r in meshes:
                    d=OUT/"native"/r
                    d.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/r,d)
                editor("reopen")
                assert game.read(OUT/"reopen.json")==game.read(OUT/"import.json")
                game.write(OUT/"native-ready.json",{r.as_posix():game.digest(OUT/"native"/r) for r in meshes})
            else:
                for r in meshes:
                    assert game.digest(OUT/"native"/r)==game.read(OUT/"native-ready.json")[r.as_posix()]
                    shutil.copy2(OUT/"native"/r,game.host/r)
            names=list(combined.values())
            game.write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
            cook="Exterior748FaceFitCook" if FIT else "Exterior748Cook"
            container="zzzzzExterior748Final_748_P" if FIT else "zzzzzExterior748_748_P"
            game.bundle(OUT,Path(names[0][6:]),cook,assets_only=True,extra_assets=names[1:],container_name=container)
    else: raise ValueError(action)

if __name__=="__main__": run(sys.argv[1])
