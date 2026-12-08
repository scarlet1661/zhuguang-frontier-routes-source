"""Build a removable asset overlay in the isolated Unreal host."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior
game=exterior.game

def editor(phase):
    attempt=1
    while (OUT/f"seat-{phase}-{attempt}.log").exists() or (OUT/f"seat-{phase}-{attempt}-safety.json").exists():
        attempt+=1
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
    env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(OUT),WF_DECK_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(args,game.host,f"seat-{phase}-{attempt}",OUT,env)
    assert (OUT/f"native-{phase}.json").is_file()

def build():
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    assets=game.read(OUT/"geometry.json")["assets"]
    names={p:r["asset"] for p,r in assets.items()}
    mats={s:"/Game/Wayfarer/Materials/Instances/MI_"+s for r in assets.values() for s in r["slots"]}
    files=exterior.dependencies({**names,**mats})
    private=["/Game/Wayfarer/PilotSeat756/"+s for s in ("M_K01_SeatWeave","T_K01_SeatWeave_BC","T_K01_SeatWeave_N")]
    packages=[*names.values(),*private]
    rels=[exterior.relative(p) for p in packages]
    assert all(exterior.relative(n) in files for n in names.values())
    inputs={p.relative_to(OUT).as_posix():game.digest(p) for d in ("fbx","textures") for p in (OUT/d).iterdir() if p.is_file()}
    assert len(inputs)==len(assets)+2
    if (OUT/"bundle/files.json").exists():
        assert inputs==game.read(OUT/"imported-inputs.json")
        return
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(files))
        for p in private:
            rel=exterior.relative(p)
            target=game.host/rel
            assert not (LAB/rel).exists() and target.resolve().is_relative_to((game.host/"Content").resolve())
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                hold=OUT/"host-hold"/rel
                assert not hold.exists()
                hold.parent.mkdir(parents=True,exist_ok=True)
                os.replace(target,hold)
                stack.callback(os.replace,hold,target)
            else:
                stack.callback(target.unlink,missing_ok=True)
        if not (OUT/"native-ready.json").exists():
            editor("import")
            editor("reopen")
            assert game.read(OUT/"native-import.json")==game.read(OUT/"native-reopen.json")
            assert game.read(OUT/"fabric-import.json")==game.read(OUT/"fabric-reopen.json")
            for rel in rels:
                dst=OUT/"native"/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dst)
            game.write(OUT/"imported-inputs.json",inputs)
            game.write(OUT/"native-ready.json",{r.as_posix():game.digest(OUT/"native"/r) for r in rels})
        else:
            assert inputs==game.read(OUT/"imported-inputs.json")
            for rel in rels:
                assert game.digest(OUT/"native"/rel)==game.read(OUT/"native-ready.json")[rel.as_posix()]
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        game.write(OUT/"asset.json",dict(asset=packages[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(packages[0][6:]),"K01PilotSeat756Cook",assets_only=True,extra_assets=packages[1:],container_name="zzzzzzzzK01PilotSeat756B_756_P")

if __name__=="__main__":
    build()
