"""Cook one private door material and photograph it with the MAIN748 ordinary client."""
import os
import shutil
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/DoorPaint749/finish"
BASE=LAB/"Automation/Evidence/Exterior748"
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import review as camera
import prepare as exterior
from prepare import game, observe_stop_request, reserve
from Workflow import plan

MESH="/Game/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_CargoDoor_Fore"
PRIVATE="/Game/Wayfarer/DoorPaint749/"
ADDED=[PRIVATE+x for x in ("MI_C03_ForeDoorPaint","T_C03_ForeDoorPaint_BC","T_C03_ForeDoorPaint_ORM")]
PROGRAM=LAB/"Builds/Wayfarer-DoorPaint749-Finish/Windows"
read,write,sha=game.read,game.write,game.digest
relative=exterior.relative


def editor(phase):
    label=phase+"-1"
    i=1
    while (OUT/(label+".log")).exists():
        i+=1
        label=phase+"-"+str(i)
    env=dict(os.environ,WF_PAINT_LAB=str(LAB),WF_PAINT_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
          "-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
    with reserve("texture"):
        game.run_tool(args,game.host,label,OUT,env)
    assert read(OUT/(phase+".json"))["passed"]


def cook():
    before=read(BASE/"normal/static.json")
    assert before["passed"] and before["version"]==748 and read(BASE/"desktop-installation.json")["version"]==748
    inputs=exterior.dependencies({"door":MESH})
    frozen={k:sha(p) for k,p in inputs.items()}
    assert frozen[relative(MESH)]=="e6b045c67eda30f4e0123242a833b392451ffa0a492066e40cb2c88b0469ecb7"
    assert all(not (LAB/relative(n)).exists() for n in ADDED)
    game.guard.idle(game.host)
    exterior.OUT=OUT
    native=OUT/"native"
    pins=OUT/"native-ready.json"
    with exterior.stage(inputs):
        if not pins.exists():
            editor("create")
            editor("reopen")
            assert read(OUT/"create.json")==read(OUT/"reopen.json")
            new={}
            for n in [MESH,*ADDED]:
                rel=relative(n)
                dst=native/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dst)
                new[rel.as_posix()]=sha(dst)
            write(pins,new)
        else:
            new=read(pins)
            for n in [MESH,*ADDED]:
                rel=relative(n)
                assert sha(native/rel)==new[rel.as_posix()]
                dst=game.host/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                if n in ADDED and dst.exists():assert sha(dst)==new[rel.as_posix()]
                shutil.copy2(native/rel,dst)
        if not (OUT/"bundle/files.json").exists():
            write(OUT/"asset.json",dict(asset=MESH,cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(MESH[6:]),"DoorPaint749FinishCook",extra_assets=ADDED,assets_only=True,
                        container_name="zzzzzzForeDoorPaint749_749_P")
        # These three private assets only occupy this temporary host for the cook.
        for n in ADDED:
            p=game.host/relative(n)
            assert p.resolve().is_relative_to((game.host/"Content/Wayfarer/DoorPaint749").resolve()) and sha(p)==new[relative(n).as_posix()]
            p.unlink()
    assert all(sha(inputs[k])==v for k,v in frozen.items())
    write(OUT/"protected.json",{k.as_posix():v for k,v in frozen.items()})


def stage():
    static=read(BASE/"normal/static.json")
    p=Path(static["root"])
    assert static["version"]==748 and static["passed"] and not static["testOnly"]
    assert PROGRAM.resolve().is_relative_to((LAB/"Builds").resolve()) and PROGRAM.resolve()!=p.resolve()
    sources={n:(p/n,h) for n,h in static["hashes"].items()}
    for n,h in read(OUT/"bundle/files.json").items():
        assert Path(n).name==n
        key="WayfarerCandidate/Content/Paks/"+n
        assert key not in sources
        sources[key]=(OUT/"bundle"/n,h)
    for name,(source,digest) in sources.items():
        target=PROGRAM/name
        assert target.resolve().is_relative_to(PROGRAM.resolve()) and not target.is_symlink()
        assert not {"saved","playerdata","userdata","verification"}&{p.lower() for p in Path(name).parts}
        assert sha(source)==digest
        if not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(source,target)
        assert sha(target)==digest
    return static


def capture():
    static=stage()
    camera.OUT=OUT
    for h in (720,1080):
        original=BASE/"shipping/final"/str(h)/"door"
        receipt=read(original/"captures.json")
        assert receipt["ordinaryClient"] and receipt["loadedContentFiles"]==read(BASE/"face-fit/bundle/files.json")
        assert receipt["clientSHA256"]==static["hashes"][game.exe.as_posix()]
        assert all(sha(original/n)==v for n,v in receipt["images"].items())
        reference=OUT/"shipping/before"/str(h)/"door"
        reference.mkdir(parents=True,exist_ok=True)
        for name in ("captures.json",*receipt["images"]):
            dest=reference/name
            if not dest.exists():os.link(original/name,dest)
            assert sha(dest)==sha(original/name)
        camera.capture(PROGRAM,static,True,"door",h)
        result=read(OUT/"shipping/after"/str(h)/"door/captures.json")
        assert result["testOnlyContent"] and result["loadedContentFiles"]==read(OUT/"bundle/files.json")


if __name__=="__main__":
    observe_stop_request()
    for action in sys.argv[1:]:
        if action=="plan":
            paths=[str(p) for p in sorted(Path(__file__).parent.glob("*.py"))]
            write(OUT/"acceptance-plan.json",plan.create(paths,task="MAIN749",test_only=True,impacts=("visual",),surfaces=2))
        elif action=="cook":cook()
        elif action=="capture":capture()
        else:raise ValueError(action)
        print("DoorPaint749",action,flush=True)
