"""Prepare a content-only door family overlay in the existing isolated Unreal host."""
import importlib.util
import os
import shutil
import sys
from pathlib import Path

from atlas import LAB, OUT, FRONT, PRIVATE
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior
_review=importlib.util.spec_from_file_location("door_coat_shipping",LAB/"Tools/Exterior748/review.py")
shipping=importlib.util.module_from_spec(_review)
_review.loader.exec_module(shipping)
from prepare import game, observe_stop_request, reserve
from Workflow import plan

BASE=LAB/"Automation/Evidence/Exterior748"
PROGRAM=LAB/"Builds/Wayfarer-DoorCoat750-Review/Windows"
read,write,sha=game.read,game.write,game.digest
relative=exterior.relative


def editor(phase):
    suffix=1
    while (OUT/f"{phase}-{suffix}.log").exists():suffix+=1
    label=f"{phase}-{suffix}"
    env=dict(os.environ,WF_DOOR_LAB=str(LAB),WF_DOOR_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
          "-script="+str(Path(__file__).with_name("native.py")),*game.guard.FLAGS]
    with reserve("texture"):game.run_tool(args,game.host,label,OUT,env)
    assert read(OUT/(phase+".json"))["passed"]


def cook():
    spec=read(OUT/"coats.json")
    rows=spec["doors"]
    names={r["name"]:r["mesh"] for r in rows}
    originals=exterior.dependencies(names)
    for r in rows:assert sha(originals[relative(r["mesh"])])==r["meshSHA256"]
    private=[PRIVATE+"T_C03_DoorCoat_Masks",*
        sorted({PRIVATE+r["parent"].split("/")[-1]+"_DoorCoat" for r in rows}),*[r["instance"] for r in rows]]
    assert len(private)==13 and all(not (LAB/relative(p)).exists() for p in private)
    target=[*names.values(),*private]
    assert all(not (game.host/relative(p)).exists() for p in private),"Private staging path already occupied"
    pins=OUT/"native-ready.json"
    hashes={r.as_posix():sha(p) for r,p in originals.items()}
    exterior.OUT=OUT
    game.guard.idle(game.host)
    with exterior.stage(originals):
        try:
            if not pins.exists():
                editor("create")
                editor("reopen")
                assert read(OUT/"create.json")==read(OUT/"reopen.json")
                new={}
                for p in target:
                    rel=relative(p)
                    dest=OUT/"native"/rel
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/rel,dest)
                    new[rel.as_posix()]=sha(dest)
                write(pins,new)
            else:
                new=read(pins)
                for p in target:
                    rel=relative(p)
                    dest=game.host/rel
                    assert sha(OUT/"native"/rel)==new[rel.as_posix()]
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(OUT/"native"/rel,dest)
            if not (OUT/"bundle/files.json").exists():
                write(OUT/"asset.json",dict(asset=target[0],cookSinglePackageNoRefs=True))
                game.bundle(OUT,Path(target[0][6:]),"DoorCoat750Cook",extra_assets=target[1:],assets_only=True,
                            container_name="zzzzzzDoorCoat750_750_P")
        finally:
            for p in private:
                dest=game.host/relative(p)
                assert dest.resolve().is_relative_to((game.host/"Content/Wayfarer/DoorCoat750").resolve())
                dest.unlink(missing_ok=True)
    assert sha(LAB/"Content/Vessels/C03/bindings.json")==spec["bindingsSHA256"]
    assert all(sha(LAB/r)==s for r,s in hashes.items())
    write(OUT/"protected.json",hashes)


def stage():
    static=read(BASE/"normal/static.json")
    assert static["passed"] and static["version"]==748 and not static["testOnly"]
    src=Path(static["root"])
    additions={}
    for folder in [FRONT/"finish/bundle",OUT/"bundle"]:
        for n,h in read(folder/"files.json").items():
            assert Path(n).name==n
            key="WayfarerCandidate/Content/Paks/"+n
            assert key not in static["hashes"] and key not in additions
            additions[key]=(folder/n,h)
    sources={n:(src/n,h) for n,h in static["hashes"].items()}
    sources.update(additions)
    for n,(source,h) in sources.items():
        dest=PROGRAM/n
        assert dest.resolve().is_relative_to(PROGRAM.resolve()) and not dest.is_symlink()
        assert not {"saved","userdir","playerdata","verification"}&{p.lower() for p in Path(n).parts}
        assert sha(source)==h
        if not dest.exists():
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.link(source,dest)
        assert sha(dest)==h
    assert {p.name for p in (PROGRAM/"WayfarerCandidate/Content/Paks").glob("*.utoc")}=={
        Path(n).name for n in sources if n.startswith("WayfarerCandidate/Content/Paks/") and n.endswith(".utoc")}
    write(OUT/"installed-review-overlays.json",{Path(n).name:h for n,(_,h) in additions.items()})
    return static


def wide():
    static=stage()
    shipping.OUT=OUT
    for height in (720,1080):
        prior=FRONT/"finish/shipping/after"/str(height)/"door"
        base=OUT/"shipping/before"/str(height)/"door"
        base.mkdir(exist_ok=True,parents=True)
        old=read(prior/"captures.json")
        assert old["loadedContentFiles"]==read(FRONT/"finish/bundle/files.json")
        for n in ("captures.json",*old["images"]):
            if not (base/n).exists():os.link(prior/n,base/n)
            assert sha(prior/n)==sha(base/n)
        shipping.capture(PROGRAM,static,True,"door",height)
        new=read(OUT/"shipping/after"/str(height)/"door/captures.json")
        assert all(new[k]==old[k] for k in ("cameras","clientSHA256","seedSHA256"))


if __name__=="__main__":
    observe_stop_request()
    for action in sys.argv[1:]:
        if action=="plan":
            write(OUT/"acceptance-plan.json",plan.create([str(p) for p in Path(__file__).parent.glob("*.py")],
                task="MAIN750",test_only=True,impacts=("visual",),surfaces=4))
        elif action=="cook":cook()
        elif action=="wide":wide()
        else:raise ValueError(action)
        print("DoorCoat750",action,flush=True)
