"""Drive the E sample through both tracks in an isolated Shipping client, at recorded ship-local cameras."""
import sys
from pathlib import Path
from sliding_stage import LAB, OUT, game
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
import prepare as exterior
from beacon_distance671 import build
from GalleySinkA.client import SEED
EV = LAB / "Automation/Evidence"
OWNER = "WayfarerRuntime/Private/WayfarerAssets382Audit.inl"
NAMES = ["closed.png","left-mid.png","left-open.png","right-open.png","aisle.png","track.png"]

def observer():
    saved = game.read(EV/"PilotSeat758/normal/static.json")["sourceHashes"]
    fallback = game.read(EV/"InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    root = LAB/"Plugins/WayfarerRuntime/Source"
    pins = {n:LAB/fallback[n] for n,h in saved.items() if game.digest(root/n)!=h}
    assert all(game.digest(p)==saved[n] for n,p in pins.items())
    prior = EV/"K01CabinLockers760/observer-source"/Path(OWNER).name
    assert game.digest(prior)==game.read(EV/"K01CabinLockers760/observer/build.json")["sourceHashes"][OWNER]
    source = prior.read_text("utf8")
    begin = source.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end = source.index('\n    if(!ActionsDone)',source.index('if(++Step==5)',begin))
    readonly = OUT/"observer-source"/Path(OWNER).name
    readonly.parent.mkdir(exist_ok=True)
    block = Path(__file__).with_name("sliding_camera.inl").read_text("utf8")
    readonly.write_bytes((source[:begin]+block.rstrip()+source[end:]).encode("utf8"))
    pins[OWNER] = readonly
    folder = OUT/"observer"
    if not (folder/"build.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"observer-authorization.json",0)
        with exterior.reserve("build"):
            build(folder,754,isolated_sources=pins)
    result=game.read(folder/"build.json")
    assert result["hostRestored"] and result["sourceHashes"]==dict(saved,**{OWNER:game.digest(readonly)})
    binary = folder/result["binary"]
    assert game.digest(binary)==result["sha256"]
    return binary

def verify_sample(metrics):
    rows=metrics["samples"]
    assert metrics["normalEntry"] and metrics["normalSessionUnchanged"]
    assert [r["file"] for r in rows]==NAMES
    assert [(r["leftCm"],r["rightCm"]) for r in rows]==[(0,0),(42,0),(98,0),(0,-98),(0,0),(67,0)]
    expected={k:r["triangles"] for k,r in game.read(OUT/"geometry.json")["assets"].items()}
    assert all(r["parts"]==expected for r in rows)

def photo(height):
    binary=observer()
    folder=OUT/"shipping"/str(height)
    if (folder/"phase-110.json").is_file() and not (folder/"captures.json").is_file():
        # This sample's previous Shipping run finished before the older cabinet-specific receipt writer stopped.
        phase=game.read(folder/"phase-110.json"); safe=game.read(folder/"client-safety.json")
        assert phase["passed"] and phase["presentationMetrics"]["passed"] and phase["actualPackagedClient"]
        assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
        assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
        verify_sample(phase["presentationMetrics"])
        game.write(folder/"captures.json",dict(testOnly=True,installed=False,clientSha256=game.digest(binary),
                   images={k:game.digest(folder/k) for k in NAMES}, samples=phase["presentationMetrics"]["samples"]))
    elif not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=OUT/"review-bundle",height=height,
                     seed=SEED,base_version=755,fixed_step=True,expected_images=NAMES,distribution_check=verify_sample)
    receipt = game.read(folder/"captures.json")
    expected = {k:a["triangles"] for k,a in game.read(OUT/"geometry.json")["assets"].items()}
    for s in receipt["samples"]:
        assert s["parts"]==expected,(s["file"],s["parts"],expected)
    before=game.read(OUT.parent/"baseline/1080/captures.json")
    baseline=next(s for s in before["samples"] if s["file"]=="bunk.png")
    for s in receipt["samples"][:4]:
        assert all(s[k]==baseline[k] for k in ("cameraLocal","rotation","fov"))
    assert [(s["leftCm"],s["rightCm"]) for s in receipt["samples"]][:4]==[(0,0),(42,0),(98,0),(0,-98)]
    assert all(game.digest(folder/n)==receipt["images"][n] for n in NAMES)
    safety=game.read(folder/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    print("Shipping",height,receipt["images"],flush=True)

if __name__=="__main__":
    if sys.argv[1]=="build": print(observer(),flush=True)
    else: photo(int(sys.argv[1]))
