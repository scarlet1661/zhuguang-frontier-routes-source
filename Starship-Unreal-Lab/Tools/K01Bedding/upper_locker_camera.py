"""Build a single player-height oblique Shipping view of the upper galley locker."""
from pathlib import Path
import re
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "CabinLockers760"))
import observe

game = observe.game
EV = observe.EV
SOURCE = EV / "K01GalleyDrinkStudy/cradles-b/detail-r1/observer-source" / Path(observe.OWNER).name
OUT = EV / "K01BeddingStudy/galley-upper-locker-a/oblique-camera"
RELEASE = EV / "K01Bedding786/normal"


def prepare():
    original = SOURCE.read_text("utf-8")
    stock = game.read(SOURCE.parent.parent/"observer/build.json")
    assert game.digest(SOURCE) == stock["sourceHashes"][observe.OWNER]
    start = original.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end = original.index("    if(!ActionsDone)", original.index("if(++Step==2)", start))
    code = original[start:end]
    for pattern, value in (
        (r"const FVector Eyes\[\]=\{[^;]+;", "const FVector Eyes[]={FVector(-30,-59,160)};"),
        (r"const FVector Aims\[\]=\{[^;]+;", "const FVector Aims[]={FVector(-65,-213,186)};"),
        (r"const TCHAR\* Names\[\]=\{[^;]+;", 'const TCHAR* Names[]={TEXT("upper-locker.png")};'),
        (r"SetFieldOfView\(76(?:\.[fF]?)?\)", "SetFieldOfView(62.f)"),
        (r'\{"fov",76\}', '{"fov",62}'),
        (r"if\(\+\+Step==2\)", "if(++Step==1)"),
    ):
        code, count = re.subn(pattern, value, code)
        if count != 1:
            raise ValueError((pattern, count))
    path = OUT / "observer-source" / SOURCE.name
    path.parent.mkdir(parents=True, exist_ok=True)
    pins = game.read(RELEASE/"acceptance-plan.json")["options"].get("baseline_sources", {})
    roots = observe.LAB/"Plugins/WayfarerRuntime/Source"
    native = (observe.LAB/pins[observe.OWNER] if observe.OWNER in pins else roots/observe.OWNER)
    assert game.digest(native) == game.read(RELEASE/"static.json")["sourceHashes"][observe.OWNER]
    base = native.read_text("utf-8")
    a = base.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    b = base.index("    if(!ActionsDone)", base.index("if(++Step==2)", a))
    path.write_bytes((base[:a] + code + base[b:]).encode("utf-8"))
    return path


def observer(*, prepared=None, output=OUT):
    path = prepare() if prepared is None else prepared
    saved = game.read(RELEASE/"static.json")["sourceHashes"]
    roots = observe.LAB / "Plugins/WayfarerRuntime/Source"
    fallback = game.read(RELEASE/"acceptance-plan.json")["options"].get("baseline_sources", {})
    pins = {n:observe.LAB/fallback[n] if n in fallback else EV/"K01BeddingStudy/living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"/n for n,h in saved.items()
            if n != observe.OWNER and game.digest(roots/n) != h}
    assert all(game.digest(src) == saved[name] for name,src in pins.items())
    pins[observe.OWNER] = path
    folder = output / "observer"
    if not (folder/"build.json").is_file():
        observe.exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(), output/"build-authorization.json", 0)
        with observe.exterior.reserve("build"):
            observe.build(folder, 754, isolated_sources=pins)
    report = game.read(folder/"build.json")
    assert report["hostRestored"] and report["sourceHashes"] == dict(saved, **{observe.OWNER:game.digest(path)})
    binary = folder/report["binary"]
    assert game.digest(binary) == report["sha256"]
    return binary


if __name__ == "__main__":
    print(prepare() if sys.argv[1:] == ["prepare"] else observer(), flush=True)
