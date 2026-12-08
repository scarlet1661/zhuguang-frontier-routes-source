"""Mount each fixed-tap revision over its predecessor in the same Shipping client."""
import os
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
EVIDENCE=LAB/"Automation/Evidence"
BASE=EVIDENCE/"K01GalleyDrinkStudy/cradles-b/detail-r1"
FIRST=EVIDENCE/"K01GalleySinkStudy/fixed-a"
first_fit="--first-fit" in sys.argv
OUT=FIRST if first_fit else FIRST/"fit-r2"
UNDERLAY=BASE if first_fit else FIRST
sys.path.insert(0,str(LAB/"Tools"))
from CargoDeck753.prepare import game, exterior, stage_meshes

SEED=EVIDENCE/"Circuit16/normal/shipping/720/crew-seed.json"
NAMES=["galley.png","galley-close.png"]


def combined_bundle(output=OUT,underlay=UNDERLAY):
    target=output/"review-bundle"
    target.mkdir(exist_ok=True)
    contents={}
    for source in (underlay/"review-bundle",output/"bundle"):
        for name,sha in game.read(source/"files.json").items():
            assert Path(name).name==name and name not in contents
            assert game.digest(source/name)==sha
            if not (target/name).exists():
                os.link(source/name,target/name)
            assert game.digest(target/name)==sha
            contents[name]=sha
    game.write(target/"files.json",contents)
    return target


def photograph(height,packet):
    info=game.read(BASE/"observer/build.json")
    exe=BASE/"observer"/info["binary"]
    before=BASE/"shipping/after"/str(height)
    after=OUT/"shipping"/str(height)
    ref=game.read(before/"captures.json")
    assert game.digest(exe)==info["sha256"]==ref["clientSha256"]
    assert set(ref["images"])==set(NAMES)
    assert all(game.digest(before/img)==sha for img,sha in ref["images"].items())
    if not (after/"captures.json").exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=exe,folder=after,bundle_dir=packet,height=height,
                     seed=SEED,base_version=755,fixed_step=True,expected_images=NAMES)
    actual=game.read(after/"captures.json")
    assert actual["clientSha256"]==ref["clientSha256"]
    old_by_name={s["file"]:s for s in ref["samples"]}
    for sample in actual["samples"]:
        base=old_by_name[sample["file"]]
        assert all(sample[k]==base[k] for k in ("cameraLocal","rotation","fov","seated","lockerParts"))
    safe=game.read(after/"client-safety.json")
    assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    assert all(game.digest(after/n)==actual["images"][n]!=ref["images"][n] for n in NAMES)
    print("Shipping",height,actual["images"],flush=True)


if __name__=="__main__":
    action=sys.argv[1]
    if action in ("stage","review"):
        if first_fit:
            stage_meshes(OUT,"K01GalleyFixedTapACook","zzzzzzzzzzzzzzzK01GalleyFixedTapA_763_P")
        else:
            stage_meshes(OUT,"K01GalleyFixedTapSeatCook","zzzzzzzzzzzzzzzzK01GalleyFixedTapFitA_764_P")
        if action=="review":
            packet=combined_bundle()
            for height in (720,1080):
                photograph(height,packet)
    elif action=="photo":
        photograph(int(sys.argv[2]),combined_bundle())
    else:
        raise ValueError(action)
