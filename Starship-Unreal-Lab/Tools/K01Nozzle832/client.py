"""Mount the nozzle and shroud in the normal Kestrel assembly, photograph it, and prepare its private playable."""
import argparse
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
EV = LAB / "Automation/Evidence"
OUT = EV / "K01Nozzle832"
PREV = EV / "K01Windshield831"
BASE = PREV / "assets/2e27fa1a4817"
NORMAL = EV / "VesselSwitch821/normal"
HISTORIC = EV / "K01ShellMatch830/shipping/after"
SEED = EV / "Surface577/terminal-r10/shipping/720/crew-seed.json"
CHANGED = {"part_02475", "part_02476", "part_02484"}
PROTECTED = {"forward", *(f"part_{i:05d}" for i in (2478,2479,2487,2488,*range(2513,2521)))}
STERN = "stern-whole.png"
BOARD = "haven-glass.png"
sys.path[:0] = [str(LAB/"Tools/Exterior748"),str(LAB/"Tools/K01Bedding")]
from outlet827_stage import game, exterior, use_host_shell, background_scope
from meal_step_runtime_build import observe
from service_wall_b3_client import packet
from galley_open_client import prepare_playable


def build():
    from Build516.benchmark import H
    folder = OUT / "observer"
    folder.mkdir(parents=True, exist_ok=True)
    baseline = game.read(PREV/"observer/build.json")
    hashes = baseline["sourceHashes"].copy()
    options = game.read(NORMAL/"acceptance-plan.json")["options"]
    pins = {name:LAB/path for name,path in options["baseline_sources"].items()}
    src = LAB / "Plugins/WayfarerRuntime/Source"
    present = "WayfarerRuntime/Private/WayfarerExteriorPresentation411.h"
    for key in (present,observe.OWNER):
        pins[key] = PREV/"observer"/Path(key).name
    assert all(game.digest(pins.get(k,src/k)) == sha for k,sha in hashes.items())

    def replace_pin(key,code):
        dest = folder/Path(key).name
        raw = code.encode("utf8")
        if not dest.exists() or dest.read_bytes() != raw:
            dest.write_bytes(raw)
        pins[key] = dest
        hashes[key] = game.digest(dest)

    code = pins[present].read_text("utf8")
    for old,new in (
        ("        UStaticMeshComponent* Hull = nullptr;",
         '        const bool PrivateNozzles = FPackageName::DoesPackageExist(TEXT("/Game/K01Nozzle832/Meshes/part_02484"));\n        UStaticMeshComponent* Hull = nullptr;'),
        ('const FString Path = TEXT("/Game/K01ShellMatch830/Meshes/") + Id;',
         'const FString Path = (PrivateNozzles && Id == TEXT("part_02484") ? TEXT("/Game/K01Nozzle832/Meshes/") : TEXT("/Game/K01ShellMatch830/Meshes/")) + Id;'),
        ("        // Retain the four independent", (HERE/"configure.inl").read_text("utf8")+"\n        // Retain the four independent"),
    ):
        assert code.count(old) == 1
        code = code.replace(old,new)
    replace_pin(present,code)
    audit = pins[observe.OWNER].read_text("utf8")
    previous_view = (HERE.parent/"K01Windshield831/observer.inl").read_text("utf8")
    assert audit.count(previous_view) == 1
    replace_pin(observe.OWNER,audit.replace(previous_view,(HERE/"observer.inl").read_text("utf8")))
    record = folder/"build.json"
    if not record.exists() or game.read(record)["sourceHashes"] != hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve("build"):
            observe.build(folder,809,isolated_sources=pins)
    receipt = game.read(record)
    exe = folder/receipt["binary"]
    assert receipt["hostRestored"] and receipt["sourceHashes"] == hashes and receipt["sha256"] == game.digest(exe)
    return exe


def mounted(assets):
    prior = game.read(PREV/"playable.json")
    assert game.digest(BASE/"mounted/files.json") == prior["bundleSha256"]
    if assets:
        return packet(BASE/"mounted",assets/"bundle",assets/"mounted")
    return BASE/"mounted"


def shoot(state,assets,height):
    after = state == "after"
    assert after == bool(assets)
    binary = build()
    overlay = mounted(assets)
    wide = PREV/"shipping/after"/str(height)
    historical = game.read(HISTORIC/str(height)/"captures.json")["samples"][0]
    ref = game.read(wide/"captures.json")
    boarding = next(row for row in ref["samples"] if row["file"] == BOARD)
    assert game.digest(wide/BOARD) == ref["images"][BOARD]
    assert game.read(wide/"inputs.json")["overlaySHA256"] == game.digest(BASE/"mounted/files.json")
    frames = [STERN, BOARD] if after else [STERN]
    folder = OUT/"shipping"/state/str(height)
    native = game.read(assets/"reopen.json") if after else {}
    if after:
        assert native.keys() == CHANGED
        before = game.read(OUT/"shipping/before"/str(height)/"captures.json")["samples"][0]
    pins = dict(mountedSHA256=game.digest(overlay/"files.json"),baselineBoard=str(wide/BOARD),
                baselineBoardSHA256=ref["images"][BOARD],seedSHA256=game.digest(SEED))

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        assert [r["file"] for r in metrics["samples"]] == frames
        for row in metrics["samples"]:
            camera = boarding if row["file"] == BOARD else historical
            assert all(row[k] == camera[k] for k in ("file","camera","rotation","fov","external","exposure"))
            assert (row["vpHeight"],row["vpWidth"]) == (height,height*16//9)
            parts = row["meshParts"]
            assert parts.keys() == CHANGED|PROTECTED,(parts.keys(),CHANGED|PROTECTED)
            forward = boarding["meshParts"]["forward"]
            assert all(parts["forward"][k] == forward[k] for k in ("mesh","triangles","collision"))
            for name in CHANGED:
                part = parts[name]
                assert part["collision"] == 0 and part["visible"]
                if after:
                    assert part["mesh"] == f"/Game/K01Nozzle832/Meshes/{name}.{name}"
                    assert part["triangles"] == native[name]["triangles"]
                    assert {k:v.rsplit(".",1)[0] for k,v in part["materials"].items()} == native[name]["bindings"]
                    assert all(part[k] == before["meshParts"][name][k] for k in ("location","rotation","scale"))
                else:
                    assert all(part[k] == historical["meshParts"][name][k] for k in ("mesh","triangles","collision"))
            if after:
                for name in PROTECTED:
                    assert parts[name] == before["meshParts"][name],(name,parts[name],before["meshParts"][name])

    if not (folder/"captures.json").exists():
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=overlay,seed=SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=frames,distribution_check=check)
        game.write(folder/"inputs.json",pins)
    assert game.read(folder/"inputs.json") == pins
    phase = game.read(folder/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    safe = game.read(folder/"client-safety.json")
    assert safe["exitCode"] == safe["windows"] == safe["endpoints"] == 0
    images = game.read(folder/"captures.json")
    assert images["clientSha256"] == game.digest(binary)
    assert all(game.digest(folder/n) == sha for n,sha in images["images"].items())
    print(folder,flush=True)


def playable(assets):
    previous = game.read(PREV/"playable.json")
    launch = Path(previous["launcher"])
    assert game.digest(launch) == previous["launcherSha256"]
    prepare_playable(build(),output=OUT,build_name="K01-Nozzle-832-"+assets.name,
                     release_manifest=NORMAL/"static.json",overlay=mounted(assets))
    path = OUT/"playable.json"
    data = game.read(path)
    launcher = Path(data["workingDirectory"])/launch.name
    if not launcher.exists():
        shutil.copy2(launch,launcher)
    save = Path(data["isolatedSave"])
    assert save.is_relative_to(launcher.parent) and save.stat().st_nlink == 1
    assert game.digest(launcher) == previous["launcherSha256"]
    game.write(path,dict(data,launcher=str(launcher),launcherSha256=previous["launcherSha256"],installedOnDesktop=False))
    print(launcher,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","before","after","playable"))
    parser.add_argument("assets",nargs="?",type=Path)
    parser.add_argument("--height",choices=(720,1080),type=int)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    with background_scope(OUT,task="K01 private two-engine shroud and outlet"):
        if args.mode == "build":
            print(build(),flush=True)
        elif args.mode == "playable":
            playable(args.assets.resolve(strict=True))
        else:
            for h in ([args.height] if args.height else (1080,720)):
                shoot(args.mode,args.assets.resolve(strict=True) if args.assets else None,h)
