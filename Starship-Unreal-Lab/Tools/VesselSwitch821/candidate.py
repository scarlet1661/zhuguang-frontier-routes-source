"""Build the reviewed Gemini 47 collision grouping on the exact MAIN820 sources."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
sys.path.insert(0, str(LAB / "Tools/K01Bedding"))
from galley_upper_client import use_host_shell
from meal_step_runtime_build import observe, game
from service_wall_b3_client import background_scope

OUT = LAB / "Automation/Evidence/VesselSwitch821"
BASE = LAB / "Automation/Evidence/K01GalleyDining820/normal"
SOURCE = LAB / "Plugins/WayfarerRuntime/Source"
OWNER = "WayfarerRuntime/Private/WayfarerVesselInterior.cpp"
GEMINI = LAB.parent / "交付包/Antigravity-逐光美术/47-听澜增量与多船性能"
PATCH = GEMINI / "patches/0002-vessel-switch-c03-scene-build-item10.patch"


def selection():
    base = game.read(BASE / "runtime/runtime-selection.json")
    old = base["sourceHashes"]
    # git apply runs outside the repository, in a fresh tree with only the owned source.
    tree = OUT / "patch-input"
    candidate = tree / "Plugins/WayfarerRuntime/Source" / OWNER
    candidate.parent.mkdir(parents=True, exist_ok=True)
    rollback = OUT / "previous-source" / OWNER
    if not rollback.exists():
        assert game.digest(SOURCE / OWNER) == old[OWNER]
        rollback.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / OWNER, rollback)
    assert game.digest(rollback) == old[OWNER]
    if not candidate.exists():
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            one = root / candidate.relative_to(tree)
            one.parent.mkdir(parents=True)
            shutil.copyfile(rollback, one)
            subprocess.run(["git", "apply", "--no-index", str(PATCH)], cwd=root, check=True)
            shutil.copyfile(one, candidate)
    key = game.digest(candidate)
    assert key != old[OWNER]
    pins = {n: LAB / p for n,p in base["baselineSources"].items()}
    assert game.digest(SOURCE / OWNER) in (old[OWNER],key)
    assert all(game.digest(pins.get(n, SOURCE / n)) == v for n,v in old.items() if n != OWNER)
    pins[OWNER] = candidate
    want = {**old, OWNER:key}
    inputs = dict(baselineVersion=820, source=OWNER, before=old[OWNER], after=key,
                  patchSHA256=game.digest(PATCH), bindingSHA256=game.digest(LAB/"Content/Vessels/C03/bindings.json"),
                  baselineManifestSHA256=game.digest(BASE/"runtime/runtime-selection.json"))
    record = OUT / "selection.json"
    if record.exists():
        assert inputs == game.read(record)
    else:
        game.write(record, inputs)
    return pins,want


def compile_candidate(probe=False):
    from Build516.benchmark import H
    pins,want = selection()
    if probe:
        auditor = observe.OWNER
        src = pins.get(auditor, SOURCE / auditor)
        stock = src.read_text(encoding="utf-8")
        marker = '    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){'
        assert stock.count(marker) == 1
        dst = OUT / "probe-source" / Path(auditor).name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(stock.replace(marker, (HERE/"contact.inl").read_text("utf-8")+"\n"+marker).encode("utf-8"))
        pins[auditor] = dst
        want[auditor] = game.digest(dst)
    directory = OUT / ("observer" if probe else "ordinary")
    receipt = directory / "build.json"
    if not receipt.exists():
        observe.exterior.observe_stop_request()
        with observe.exterior.reserve("build"):
            game.guard.idle(H)
            observe.build(directory, 809, isolated_sources=pins)
    proof = game.read(receipt)
    assert proof["sourceHashes"] == want and proof["hostRestored"]
    exe = directory / proof["binary"]
    assert game.digest(exe) == proof["sha256"]
    return exe


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="MAIN821 isolated check"):
        action = sys.argv[1]
        if action == "prepare":
            selection()
        elif action in ("build","observer"):
            print(compile_candidate(action == "observer"), flush=True)
        else:
            from VesselSwitch821.verify import run
            run(action)
