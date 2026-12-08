"""Cook the B pillow in the inspection host and photograph the two existing berth views."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import combined_bundle, exterior, game
from K01Bedding.client import photograph
from K01Bedding.pillow_b_cotton import FOLDER, MATERIAL, OUT, TEXTURE

FIT = OUT
PANEL = sys.argv[1:]==["--panel"]
if PANEL:
    OUT = FIT.parent/"pillow-b-finish"
R2 = OUT.parent/"level-head-r2"


def editor(phase):
    number = 1
    while (OUT/f"pillow-{phase}-{number}.log").exists() or (OUT/f"pillow-{phase}-{number}-safety.json").exists():
        number += 1
    cmd = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
           "-script="+str(Path(__file__).with_name("pillow_b_cotton.py")),*game.guard.FLAGS]
    env = dict(os.environ,WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,WF_VISUAL_STUDY_DIR=str(OUT),
               WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(cmd,game.host,f"pillow-{phase}-{number}",OUT,env)
    assert (OUT/("native-"+phase+".json")).is_file() and (OUT/("cotton-"+phase+".json")).is_file()


def stage():
    exterior.OUT = OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    geo = game.read(OUT/"geometry.json")
    assert game.digest(OUT/"K01-Bunk-Pillow-B.blend")==geo["blendSha256"]
    assets = {k:r["asset"] for k,r in geo["assets"].items()}
    materials = {s:"/Game/Wayfarer/Materials/Instances/MI_"+s for r in geo["assets"].values() for s in r["slots"]}
    originals = exterior.dependencies({**assets,**materials})
    new = [FOLDER+"/"+n for n in (MATERIAL,TEXTURE+"BC",TEXTURE+"N")]
    packages = [*assets.values(),*new]
    rels = [exterior.relative(p) for p in packages]
    assert all(exterior.relative(a) in originals for a in assets.values())
    inputs = {p.relative_to(OUT).as_posix():game.digest(p) for directory in ("fbx","textures")
              for p in (OUT/directory).iterdir() if p.is_file()}
    assert len(inputs)==4
    if (OUT/"bundle/files.json").exists():
        assert game.read(OUT/"imported-inputs.json")==inputs
        return
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for asset in new:
            rel = exterior.relative(asset)
            path = game.host/rel
            assert not (LAB/rel).exists() and path.resolve().is_relative_to((game.host/"Content").resolve())
            # New private packages in the scratch host. Do not overwrite pre-existing work.
            assert not path.exists(),path
            path.parent.mkdir(parents=True,exist_ok=True)
            stack.callback(path.unlink,missing_ok=True)
        if not (OUT/"native-ready.json").exists():
            editor("import")
            editor("reopen")
            assert game.read(OUT/"native-import.json")==game.read(OUT/"native-reopen.json")
            assert game.read(OUT/"cotton-import.json")==game.read(OUT/"cotton-reopen.json")
            for rel in rels:
                dest = OUT/"native"/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dest)
            game.write(OUT/"imported-inputs.json",inputs)
            game.write(OUT/"native-ready.json",{r.as_posix():game.digest(OUT/"native"/r) for r in rels})
        else:
            assert game.read(OUT/"imported-inputs.json")==inputs
            ready = game.read(OUT/"native-ready.json")
            for rel in rels:
                assert game.digest(OUT/"native"/rel)==ready[rel.as_posix()]
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        game.write(OUT/"asset.json",dict(asset=packages[0],cookSinglePackageNoRefs=True))
        label = "K01PillowBPanel" if PANEL else "K01PillowBFit"
        game.bundle(OUT,Path(packages[0][6:]),label+"Cook",assets_only=True,extra_assets=packages[1:],
                    container_name="zzzzzzzzzzzzzzzz"+label+"_776_P")


def pictures():
    packet = combined_bundle(OUT,R2)
    if PANEL:
        assert game.read(OUT/"native-reopen.json")==game.read(FIT/"native-reopen.json")
    counts = {k:v["triangles"] for k,v in game.read(OUT/"geometry.json")["assets"].items()}
    observer = OUT.parent/"player-views/observer"
    binary = observer/game.read(observer/"build.json")["binary"]
    result = {}
    for height in (1080,720):
        before = R2/"shipping"/str(height)
        witness = game.read(before/"captures.json")
        after = OUT/"shipping"/str(height)
        shot = photograph(binary,after,packet,height,witness)
        for old,new in zip(witness["samples"],shot["samples"],strict=True):
            expected = {**old,"lockerParts":{**old["lockerParts"],**counts}}
            assert new==expected,(height,new["file"],"scene, camera or pillow mesh differs")
        for name,h in shot["images"].items():
            assert witness["images"][name]==game.digest(before/name)!=h,name
        result[str(height)] = dict(before=witness["images"],after=shot["images"],
                                   cameras=shot["samples"],clientSha256=shot["clientSha256"])
        print("Shipping",height,shot["images"],flush=True)
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,photos=result))


if __name__=="__main__":
    stage()
    pictures()
