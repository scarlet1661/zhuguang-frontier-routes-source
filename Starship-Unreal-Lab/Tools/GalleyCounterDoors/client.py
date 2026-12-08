"""Delta-only cook and matched Shipping photographs with the existing galley save and cameras."""
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import game,exterior,stage_meshes,combined_bundle,SEED

EV=LAB/"Automation/Evidence"
BASE=EV/"K01GalleySinkStudy/fixed-a/fit-r2"
OUT=EV/"K01GalleySinkStudy/lower-cabinets/closed-detail"
OBSERVER=EV/"K01GalleyDrinkStudy/cradles-b/detail-r1/observer"


def pictures(height,binary,bundle):
    before=BASE/"shipping"/str(height)
    after=OUT/"shipping"/str(height)
    ref=game.read(before/"captures.json")
    assert game.digest(binary)==ref["clientSha256"]
    assert all(game.digest(before/n)==sha for n,sha in ref["images"].items())
    if not (after/"captures.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=after,bundle_dir=bundle,height=height,
                     seed=SEED,base_version=755,fixed_step=True,expected_images=["galley.png","galley-close.png"])
    current=game.read(after/"captures.json")
    safety=game.read(after/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    assert current["clientSha256"]==ref["clientSha256"]
    samples={s["file"]:s for s in ref["samples"]}
    for s in current["samples"]:
        assert all(s[k]==samples[s["file"]][k] for k in ("cameraLocal","rotation","fov","seated","lockerParts"))
    for n,sha in current["images"].items():
        assert game.digest(after/n)==sha!=ref["images"][n]
    print("Shipping",height,current["images"],flush=True)


def main():
    stage_meshes(OUT,"K01GalleyCounterClosedCook","zzzzzzzzzzzzzzzzzK01GalleyCounterClosed_765_P")
    bundle=combined_bundle(OUT,BASE)
    observer=game.read(OBSERVER/"build.json")
    binary=OBSERVER/observer["binary"]
    assert game.digest(binary)==observer["sha256"]
    for height in (720,1080):
        pictures(height,binary,bundle)


if __name__=="__main__":main()
