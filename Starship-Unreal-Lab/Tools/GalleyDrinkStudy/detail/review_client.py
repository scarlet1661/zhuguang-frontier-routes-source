"""Two player-height views, captured in the same isolated Shipping build and independent save."""
import os
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[3]
EV=LAB/"Automation/Evidence"
BASE=EV/"K01GalleyDrinkStudy/cradles-b"
OUT=BASE/"detail-r1"
sys.path.insert(0,str(LAB/"Tools/CabinLockers760"))
import observe as locker_camera

game=locker_camera.game
SEED=locker_camera.SEED
IDS=(178,179,1343,1344,1345,1346,1347,1348)
POSES=(next(p for p in locker_camera.POSES if p[0]=="galley"),
       ("galley-close",(-56,-134,161),(-95,-253,125)))
locker_camera.OUT=OUT
locker_camera.POSES=POSES
locker_camera.FRONTS=()
locker_camera.PRESERVE=IDS


def bundle():
    result=OUT/"review-bundle"
    result.mkdir(parents=True,exist_ok=True)
    sums={}
    # The refined bundle supplies all eight workstation meshes; retain the installed seat and cabinets.
    for src in (EV/"K01CabinLockers760/review-bundle",OUT/"bundle"):
        for n,h in game.read(src/"files.json").items():
            assert n==Path(n).name and n not in sums and game.digest(src/n)==h
            if not (result/n).exists():
                os.link(src/n,result/n)
            assert game.digest(result/n)==h
            sums[n]=h
    game.write(result/"files.json",sums)
    return result


def expected(state):
    if state=="after":
        return {k:v["triangles"] for k,v in game.read(OUT/"geometry.json")["assets"].items()}
    old=game.read(BASE/"geometry.json")["assets"]
    manifest={p["id"]:p for p in game.read(LAB/"SourceData/import-manifest.json")["parts"]}
    ids=[f"part_{n:05d}" for n in IDS]
    return {k:old.get(k,manifest[k])["triangles"] for k in ids}


def photos(state,heights):
    binary=locker_camera.observer()
    content=BASE/"review-bundle" if state=="before" else bundle()
    names=[p[0]+".png" for p in POSES]
    counts=expected(state)
    for h in heights:
        folder=OUT/"shipping"/state/str(h)
        if not (folder/"captures.json").exists():
            locker_camera.exterior.observe_stop_request()
            game.guard.idle(game.host)
            game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=content,height=h,
                         seed=SEED,base_version=755,fixed_step=True,expected_images=names)
        receipt=game.read(folder/"captures.json")
        assert receipt["clientSha256"]==game.digest(binary) and set(receipt["images"])==set(names)
        assert all(game.digest(folder/n)==sha for n,sha in receipt["images"].items())
        for sample in receipt["samples"]:
            assert sample["lockerParts"]==counts,(state,h,sample["lockerParts"],counts)
            assert all(sample["visible"].get(k) for k in counts)
        safe=game.read(folder/"client-safety.json")
        assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
        if state=="after":
            ref=game.read(OUT/"shipping/before"/str(h)/"captures.json")
            assert ref["clientSha256"]==receipt["clientSha256"]
            for a,b in zip(ref["samples"],receipt["samples"]):
                assert all(a[k]==b[k] for k in ("file","cameraLocal","fov","rotation","seated"))
        print(state,h,receipt["images"],flush=True)


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    action=sys.argv[1]
    if action=="before":
        photos("before",(720,1080))
    elif action=="after":
        locker_camera.stage_meshes(OUT,"K01GalleyDrinkDetailCook","zzzzzzzzzzzzzzK01GalleyDrinkDetail_762_P")
        photos("after",(720,1080))
    else:
        raise ValueError(action)
