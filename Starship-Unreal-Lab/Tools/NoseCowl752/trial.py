"""Isolate the hull overlay; reuse the released client and its matched before photographs."""
import os
from pathlib import Path
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/"Tools/DoorPaint749"))
import trial as doors
from prepare import game, observe_stop_request, reserve
from Workflow import plan

OUT = LAB/"Automation/Evidence/NoseCowl752/satin"
ASSET = "/Game/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_Hull"
SATIN = "/Game/Wayfarer/NoseCowl752/MI_C03_CowlSatin"
PROGRAM = LAB/"Builds/Wayfarer-NoseCowl752-Satin/Windows"
external = doors.exterior


def editor(phase):
    idx = 1
    while (OUT/f"{phase}-{idx}.log").exists():
        idx += 1
    env=dict(os.environ, WF_EXTERIOR_LAB=str(LAB), WF_EXTERIOR_PHASE=phase,
             WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
          "-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
    with reserve("texture"):
        game.run_tool(args,game.host,f"{phase}-{idx}",OUT,env)
    return game.read(OUT/(phase+".json"))


def cook():
    game.guard.idle(game.host)
    external.OUT=OUT
    rel=external.relative(ASSET)
    files=external.dependencies({"nose":ASSET})
    extra=external.relative(SATIN)
    assert not (LAB/extra).exists()
    files_out=[rel,extra]
    with external.stage(files):
        if not (OUT/"native-ready.json").exists():
            imported=editor("import")
            assert editor("reopen")==imported
            for asset in files_out:
                native=OUT/"native"/asset
                native.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/asset,native)
            game.write(OUT/"native-ready.json",{"sourceFBX":game.digest(OUT/"fbx/SM_C03_Hull.fbx"),
                                               "files":{a.as_posix():game.digest(OUT/"native"/a) for a in files_out}})
        else:
            record=game.read(OUT/"native-ready.json")
            assert record["sourceFBX"]==game.digest(OUT/"fbx/SM_C03_Hull.fbx")
            for asset in files_out:
                assert game.digest(OUT/"native"/asset)==record["files"][asset.as_posix()]
                (game.host/asset).parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(OUT/"native"/asset,game.host/asset)
        if not (OUT/"bundle/files.json").exists():
            game.write(OUT/"asset.json",dict(asset=ASSET,cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(ASSET[6:]),"C03NoseCowl752SatinCook",extra_assets=[SATIN],assets_only=True,
                        container_name="zzzzzzC03NoseCowl752Satin_752_P")
        private=game.host/extra
        assert private.resolve().parent==(game.host/"Content/Wayfarer/NoseCowl752").resolve()
        assert game.digest(private)==game.digest(OUT/"native"/extra)
        private.unlink()


if __name__=="__main__":
    observe_stop_request()
    for action in sys.argv[1:]:
        if action=="plan":
            paths=[str(p) for p in sorted(Path(__file__).parent.glob("*.py"))]
            game.write(OUT/"acceptance-plan.json",plan.create(paths,task="MAIN752-C03-nose-A",test_only=True,
                                                             impacts=("visual",),surfaces=2))
        elif action=="cook":
            cook()
        elif action=="capture":
            doors.OUT=OUT
            doors.PROGRAM=PROGRAM
            doors.capture()
        else:
            raise ValueError(action)
        print("NoseCowl752",action,flush=True)
