"""Open the B2 seat in the isolated client, using the same fabric, camera and save as B."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
BASE=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
OUT=BASE.parent/"open-frame-b2"
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior
sys.path.insert(0,str(LAB/"Tools"))
from CargoDeck753.prepare import stage_meshes

game=exterior.game
FABRIC=Path("Content/Wayfarer/PilotSeat756")
BASELINE=BASE/"shipping/after"


def merge_overlays():
    destination=OUT/"review-bundle"
    destination.mkdir(exist_ok=True)
    manifest={}
    for bundle in (BASE/"bundle",OUT/"bundle"):
        for name,checksum in game.read(bundle/"files.json").items():
            src=bundle/name
            dst=destination/name
            assert Path(name).name==name and name not in manifest and game.digest(src)==checksum,name
            if not dst.exists():
                os.link(src,dst)
            assert game.digest(dst)==checksum,name
            manifest[name]=checksum
    game.write(destination/"files.json",manifest)


def stage():
    exterior.OUT=OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    source=game.read(BASE/"native-ready.json")
    with ExitStack() as clean:
        for name in ("M_K01_SeatWeave","T_K01_SeatWeave_BC","T_K01_SeatWeave_N"):
            rel=FABRIC/(name+".uasset")
            original=BASE/"native"/rel
            assert game.digest(original)==source[rel.as_posix()]
            dest=game.host/rel
            assert dest.resolve().is_relative_to((game.host/FABRIC).resolve())
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():
                if game.digest(dest)==source[rel.as_posix()]:
                    continue
                hold=OUT/"host-hold"/rel
                assert not hold.exists()
                hold.parent.mkdir(parents=True,exist_ok=True)
                os.replace(dest,hold)
                clean.callback(os.replace,hold,dest)
            else:
                clean.callback(dest.unlink,missing_ok=True)
            shutil.copy2(original,dest)
        stage_meshes(OUT,"K01PilotSeatB2Cook","zzzzzzzzzK01PilotSeatB2_757_P")
    merge_overlays()


def capture(height,bundle=None):
    assert height in (720,1080)
    exterior.OUT=OUT
    exterior.observe_stop_request()
    record=game.read(BASE/"observer/build.json")
    binary=BASE/"observer"/record["binary"]
    assert game.digest(binary)==record["sha256"]
    reference=BASELINE/str(height)
    previous=game.read(reference/"captures.json")
    assert previous["clientSha256"]==record["sha256"]
    assert all(game.digest(reference/name)==h for name,h in previous["images"].items())
    folder=OUT/"shipping/after"/str(height)
    shots=["aisle.png","rear-quarter.png","pilot-eye.png"]
    if not (folder/"captures.json").is_file():
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=bundle or OUT/"review-bundle",
                     height=height,seed=LAB/"Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json",
                     base_version=755,fixed_step=True,expected_images=shots)
    result=game.read(folder/"captures.json")
    assert result["clientSha256"]==record["sha256"]
    assert [s["file"] for s in result["samples"]]==shots
    assert all(game.digest(folder/name)==h for name,h in result["images"].items())
    expected={p:r["triangles"] for p,r in game.read(OUT/"geometry.json")["assets"].items()}
    for before,after in zip(previous["samples"],result["samples"]):
        for key in ("file","cameraLocal","rotation","fov","seated","labels"):
            assert before[key]==after[key],(before[key],after[key],key)
        assert after["chair"]==expected,(after["chair"],expected)
    safety=game.read(folder/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0,safety
    print("Accepted",height,expected,flush=True)


if __name__=="__main__":
    if sys.argv[1]=="stage":
        stage()
    elif sys.argv[1]=="capture":
        for number in (720,1080):
            capture(number)
