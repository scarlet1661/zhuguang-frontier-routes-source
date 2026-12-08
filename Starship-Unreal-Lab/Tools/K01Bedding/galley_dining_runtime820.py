"""Promote the six photographed galley gameplay sources and build ordinary Shipping."""
import os
from pathlib import Path
import shutil
import sys

from galley_upper_client import use_host_shell
from meal_step_runtime_build import BASE as DOORS, RELEASE, observe
from mess_warmer_client import OUT as WARMER
from service_wall_b3_client import background_scope
from wall_client import LAB, SEED, game

NORMAL = LAB / "Automation/Evidence/K01GalleyDining820/normal"
OUT = NORMAL / "runtime"
STOCK = LAB / "Plugins/WayfarerRuntime/Source"
APPROVED = {
    "Private/WayfarerBunkPresentation.cpp", "Private/WayfarerCabinPresentation.cpp",
    "Private/WayfarerClientHUD.cpp", "Private/WayfarerGameRuntime.cpp",
    "Private/WayfarerInteraction.cpp", "Public/WayfarerCabinPresentation.h",
}
AUDIT = observe.OWNER


def relative(path):
    return path.relative_to(LAB).as_posix()


def select():
    prior = game.read(RELEASE / "static.json")["sourceHashes"]
    run = WARMER / "observer/build.json"
    candidate = game.read(run)["sourceHashes"]
    keys = {"WayfarerRuntime/" + n for n in APPROVED}
    assert prior.keys() == candidate.keys()
    assert {k for k in prior if prior[k] != candidate[k]} == keys | {AUDIT}
    assert game.digest(STOCK / AUDIT) == prior[AUDIT]
    origins = {}
    for key in sorted(keys):
        paths = (WARMER / "source" / key, DOORS / "source-final" / key)
        origin = next(p for p in paths if p.is_file() and game.digest(p) == candidate[key])
        assert game.digest(STOCK / key) in (prior[key], candidate[key]), key
        origins[key] = origin
    expected = {**prior, **{k: candidate[k] for k in keys}}
    earlier = WARMER.parents[1] / "living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"
    pins = {}
    for key in sorted(prior.keys() - keys):
        if game.digest(STOCK / key) == expected[key]:
            continue
        source = earlier / key
        assert source.is_file() and game.digest(source) == prior[key], key
        pins[key] = source
    backups = {}
    for key in origins:
        current = STOCK / key
        archive = OUT / "previous-source" / key
        if not archive.exists():
            assert game.digest(current) == prior[key]
            archive.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(current, archive)
        assert game.digest(archive) == prior[key]
        backups[key] = relative(archive)
    for key, source in origins.items():
        current = STOCK / key
        if game.digest(current) == prior[key]:
            pending = current.with_name(current.name + ".main820.tmp")
            shutil.copy2(source, pending)
            os.replace(pending, current)
        assert game.digest(current) == candidate[key]
    destination = OUT / "runtime-selection.json"
    data = dict(task="MAIN820", baseline=relative(RELEASE / "static.json"),
                testedBuild=relative(run), testedBuildSHA=game.digest(run),
                gameplay={k: dict(source=relative(p), before=prior[k], after=candidate[k],
                                  rollback=backups[k]) for k,p in origins.items()},
                heldAudit=dict(file=AUDIT, releaseSHA=prior[AUDIT], excludedObserverSHA=candidate[AUDIT]),
                baselineSources={k:relative(p) for k,p in pins.items()}, sourceHashes=expected)
    if destination.is_file():
        assert game.read(destination) == data
    else:
        game.write(destination, data)
    return pins, expected


def build():
    from Build516.benchmark import H
    pins, wanted = select()
    report = OUT / "build.json"
    if not report.is_file():
        observe.exterior.observe_stop_request()
        game.guard.idle(H)
        with observe.exterior.reserve("build"):
            observe.build(OUT, 809, isolated_sources=pins)
    compiled = game.read(report)
    assert compiled["sourceHashes"] == wanted and compiled["ordinarySources"] and compiled["hostRestored"]
    image = OUT / compiled["binary"]
    assert game.digest(image) == compiled["sha256"]
    return image


def smoke():
    built = game.read(OUT / "build.json")
    release = game.read(NORMAL / "static.json")
    assert release["sourceHashes"] == built["sourceHashes"]
    assert release["hashes"][game.exe.as_posix()] == built["sha256"]
    target = NORMAL / "shipping/720"
    if not (target / "captures.json").is_file():
        observe.exterior.observe_stop_request()
        game.capture("BunkDoors782", folder=target, height=720, base_version=820,
                     base_content_only=True, fixed_step=True, seed=SEED)
    phase = game.read(target / "phase-110.json")
    captures = game.read(target / "captures.json")
    proof = phase["presentationMetrics"]
    safety = game.read(target / "client-safety.json")
    assert phase["passed"] and phase["actualPackagedClient"] and not captures["testOnly"]
    assert proof["normalEntry"] and proof["normalSessionUnchanged"] and proof["bothDoorsReturned"]
    assert captures["clientSha256"] == built["sha256"]
    assert all(game.digest(target/n) == h for n,h in captures["images"].items())
    assert not any(phase[k] for k in ("personalSaveAccessed","osInput","nativeWindow"))
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    receipt = NORMAL / "client720.json"
    game.write(receipt, dict(passed=True, sha256=built["sha256"], pid=None, testOnly=False, normalEntry=True,
                            normalSessionUnchanged=True, bothBerthDoorsReturned=True, output=str(target),
                            personalSaveAccessed=False, osInput=False, nativeWindows=0, resolution=[1280,720],
                            phaseSHA=game.digest(target/"phase-110.json"),
                            photosSHA=game.digest(target/"captures.json"), sourceSeed=game.digest(SEED)))
    return receipt


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "select":
        select()
        print(OUT / "runtime-selection.json")
    else:
        operation = {"build":build, "smoke":smoke}[action]
        if shell := shutil.which("pwsh.exe"):
            os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
        use_host_shell()
        with background_scope(OUT, task="MAIN820 ordinary Shipping " + action):
            print(operation(), flush=True)
