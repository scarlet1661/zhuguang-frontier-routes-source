"""Stage and photograph the blanket over the approved B pillow in the isolated ordinary client."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys

from blanket_weave import BASE, FOLDER, LAB, MATERIAL, OUT, TEXTURE, TAILORED
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import combined_bundle, exterior, game
from K01Bedding.client import photograph

PRIOR=BASE/"pillow-b-finish"


def editor(phase):
    number=1
    while any(OUT.glob(f"blanket-{phase}-{number}.*")) or (OUT/f"blanket-{phase}-{number}-safety.json").exists():
        number+=1
    args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
          "-script="+str(Path(__file__).with_name("blanket_weave.py")),*game.guard.FLAGS]
    env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,WF_VISUAL_STUDY_DIR=str(OUT),
             WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(args,game.host,f"blanket-{phase}-{number}",OUT,env)
    assert (OUT/("native-"+phase+".json")).is_file() and (OUT/("weave-"+phase+".json")).is_file()


def stage():
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    record=game.read(OUT/"geometry.json")
    assert game.digest(OUT/"K01-Bunk-Wool-Drape.blend")==record["blendSha256"]
    mesh=record["assets"]["part_01296"]["asset"]
    private=[FOLDER+"/"+n for n in (MATERIAL,TEXTURE+"BC",TEXTURE+"N")]
    originals=exterior.dependencies(dict(mesh=mesh,slot="/Game/Wayfarer/Materials/Instances/MI_mat_0128"))
    assert exterior.relative(mesh) in originals
    paths=[exterior.relative(pkg) for pkg in [mesh,*private]]
    input_files=[p for directory in ("fbx","textures") for p in (OUT/directory).iterdir() if p.is_file()]
    assert len(input_files)==3
    inputs={p.relative_to(OUT).as_posix():game.digest(p) for p in input_files}
    if (OUT/"bundle/files.json").exists():
        assert game.read(OUT/"imported-inputs.json")==inputs
        return
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for rel in paths[1:]:
            target=game.host/rel
            assert target.resolve().is_relative_to((game.host/"Content").resolve())
            assert not target.exists() and not (LAB/rel).exists(),target
            target.parent.mkdir(exist_ok=True,parents=True)
            stack.callback(target.unlink,missing_ok=True)
        saved=OUT/"native-ready.json"
        if saved.exists():
            assert game.read(OUT/"imported-inputs.json")==inputs
            manifest=game.read(saved)
            for rel in paths:
                assert game.digest(OUT/"native"/rel)==manifest[rel.as_posix()]
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        else:
            editor("import")
            editor("reopen")
            for name in ("native","weave"):
                assert game.read(OUT/(name+"-import.json"))==game.read(OUT/(name+"-reopen.json"))
            for rel in paths:
                copy=OUT/"native"/rel
                copy.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(game.host/rel,copy)
            game.write(OUT/"imported-inputs.json",inputs)
            game.write(saved,{rel.as_posix():game.digest(OUT/"native"/rel) for rel in paths})
        game.write(OUT/"asset.json",dict(asset=mesh,cookSinglePackageNoRefs=True))
        label="K01BlanketSewn" if TAILORED else "K01BlanketWool"
        game.bundle(OUT,Path(mesh[6:]),label+"Cook",assets_only=True,extra_assets=private,
                    container_name="zzzzzzzzzzzzzzzzz"+label+("_778_P" if TAILORED else "_777_P"))


def pictures(output=OUT, prior=PRIOR):
    packet=combined_bundle(output,prior)
    observer=BASE/"player-views/observer"
    binary=observer/game.read(observer/"build.json")["binary"]
    count=game.read(output/"geometry.json")["assets"]["part_01296"]["triangles"]
    pairs={}
    for height in (720,1080):
        before=prior/"shipping"/str(height)
        ref=game.read(before/"captures.json")
        result=photograph(binary,output/"shipping"/str(height),packet,height,ref)
        for a,b in zip(ref["samples"],result["samples"],strict=True):
            expect={**a,"lockerParts":{**a["lockerParts"],"part_01296":count}}
            assert b==expect,(height,a["file"],"scene or blanket differs")
        for name,d in ref["images"].items():
            assert d==game.digest(before/name)!=result["images"][name],name
        pairs[str(height)]=dict(before=ref["images"],after=result["images"],clientSha256=result["clientSha256"])
        print("Shipping",height,result["images"],flush=True)
    game.write(output/"photo-review.json",dict(testOnly=True,desktopInstalled=False,photos=pairs))


if __name__=="__main__":
    stage()
    pictures()
