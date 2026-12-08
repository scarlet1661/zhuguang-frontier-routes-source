"""Build a private wall overlay, and compare both living-area views on one furnished K-01."""
from pathlib import Path
import os
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import BASE as DRINK, SEED, exterior, game, stage_meshes

EVIDENCE=LAB/"Automation/Evidence"
STUDY=EVIDENCE/"K01BeddingStudy"
OUT=STUDY/"living-service-wall-b"
FINAL=OUT/"r2-stock-face"
BERTH=STUDY/"shelf-and-ceiling-a/projection-focus/final"
GALLEY=EVIDENCE/"K01GalleySinkStudy/lower-cabinets/inset-a/narrow-reveal"
RELEASE=EVIDENCE/"K01Bedding786/normal/static.json"
VIEWS={
    "berth": (STUDY/"bedside-wall-b/observer", BERTH/"shipping/aisle/after/720"),
    "galley": (DRINK/"observer", GALLEY/"shipping/720"),
}


def bundle(modified):
    output=OUT/("mounted-after-r2" if modified else "mounted-before")
    output.mkdir(parents=True,exist_ok=True)
    stock={Path(k).name:v for k,v in game.read(RELEASE)["hashes"].items()}
    files={}
    sources=[GALLEY/"review-bundle",BERTH/"mounted"]
    if modified:
        sources.append(FINAL/"bundle")
    for src in sources:
        for name,sha in game.read(src/"files.json").items():
            assert Path(name).name==name and game.digest(src/name)==sha
            if name in stock:
                assert stock[name]==sha,name
                continue
            if name in files:
                assert files[name]==sha,name
                continue
            dest=output/name
            if not dest.is_file():
                os.link(src/name,dest)
            assert game.digest(dest)==sha
            files[name]=sha
    game.write(output/"files.json",files)
    return output


def capture_one(view,variant):
    observer,source=VIEWS[view]
    spec=game.read(observer/"build.json")
    binary=observer/spec["binary"]
    reference=game.read(source/"captures.json")
    assert game.digest(binary)==spec["sha256"]==reference["clientSha256"] and spec["hostRestored"]
    additions=bundle(variant=="after")
    target=OUT/"shipping"/view/("after-r2" if variant=="after" else variant)/"720"
    pinned={"client":spec["sha256"],"release":game.digest(RELEASE),"overlays":game.digest(additions/"files.json"),
            "seed":game.digest(SEED),"reference":game.digest(source/"captures.json")}
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        assert m["wallComparison"] if view=="berth" else m["defaultCabinet"]
        for old,row in zip(reference["samples"],m["samples"],strict=True):
            for k in ("file","cameraLocal","targetLocal","rotation","fov"):
                if k in old: assert row[k]==old[k],(k,row)
            if view=="berth":
                assert row["partTriangles"]==old["partTriangles"] and row["fabric"]==old["fabric"]
            else:
                assert row["lockerParts"]==old["lockerParts"] and row["visible"]==old["visible"]
    if not (target/"captures.json").is_file():
        exterior.observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"capture-authorization.json",0)
        game.capture("Distribution725",binary=binary,folder=target,bundle_dir=additions,seed=SEED,base_version=786,
                     height=720,fixed_step=True,expected_images=list(reference["images"]),distribution_check=check)
        game.write(target/"wall-inputs.json",pinned)
    assert game.read(target/"wall-inputs.json")==pinned
    metrics=game.read(target/"phase-110.json")["presentationMetrics"]
    check(metrics)
    receipt=game.read(target/"captures.json")
    assert receipt["clientSha256"]==spec["sha256"] and receipt["testOnly"]
    assert all(game.digest(target/n)==h for n,h in receipt["images"].items())
    safe=game.read(target/"client-safety.json")
    assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    return target


if __name__=="__main__":
    exterior.observe_stop_request()
    action=sys.argv[1]
    if action=="stage":
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"native-authorization.json",0)
        stage_meshes(FINAL,"K01LivingWallRailR2Cook","zzzzzzzzzzzzzzzzzzzzzzzzzzK01LivingServiceRail_791_P")
    elif action in ("before","after"):
        for view in sys.argv[2:] or VIEWS:
            print(capture_one(view,action),flush=True)
    elif action=="review":
        for view in VIEWS:
            for variant in ("before","after"):
                print(capture_one(view,variant),flush=True)
    else:
        raise SystemExit("stage | review | before/after [berth|galley]")

