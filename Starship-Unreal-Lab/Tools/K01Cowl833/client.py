"""Photograph only the revised K-01 cowl against the two final MAIN832 cameras."""
import argparse
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
EVIDENCE = LAB / "Automation/Evidence"
OUT = EVIDENCE / "K01Cowl833"
PREV = EVIDENCE / "K01Nozzle832"
BASE = PREV / "assets/c7eba00c0a80/mounted"
NORMAL = EVIDENCE / "VesselSwitch821/normal"
SEED = EVIDENCE / "Surface577/terminal-r10/shipping/720/crew-seed.json"
FRAMES = ["stern-whole.png", "haven-glass.png"]
sys.path[:0] = [str(LAB/"Tools/Exterior748"), str(LAB/"Tools/K01Bedding")]
from outlet827_stage import game, exterior, use_host_shell, background_scope
from meal_step_runtime_build import observe
from service_wall_b3_client import packet
from galley_open_client import prepare_playable


def build():
    from Build516.benchmark import H
    folder = OUT / "observer"
    folder.mkdir(parents=True, exist_ok=True)
    baseline = PREV / "observer"
    hashes = game.read(baseline/"build.json")["sourceHashes"].copy()
    options = game.read(NORMAL/"acceptance-plan.json")["options"]
    pins = {name:LAB/path for name,path in options["baseline_sources"].items()}
    src = LAB / "Plugins/WayfarerRuntime/Source"
    present = "WayfarerRuntime/Private/WayfarerExteriorPresentation411.h"
    for key in (present, observe.OWNER):
        pins[key] = baseline / Path(key).name
    assert all(game.digest(pins.get(k,src/k)) == v for k,v in hashes.items())

    def pin(key, changes):
        code = pins[key].read_text("utf8")
        for old, new in changes:
            assert code.count(old) == 1, old
            code = code.replace(old, new)
        dest = folder / Path(key).name
        raw = code.encode("utf8")
        if not dest.is_file() or dest.read_bytes() != raw:
            dest.write_bytes(raw)
        pins[key], hashes[key] = dest, game.digest(dest)

    pin(present, [
        ('            if (Id != TEXT("part_02484")',
         '            const FString CowlPath = TEXT("/Game/K01Cowl833/Meshes/") + Id;\n'
         '            const bool RevisedCowl = Id == TEXT("part_02478") || Id == TEXT("part_02479") || Id == TEXT("part_02484");\n'
         '            if (!RevisedCowl && Id != TEXT("part_02484")'),
        ('const FString Path = (PrivateNozzles', 'const FString Path = RevisedCowl ? CowlPath : (PrivateNozzles'),
        ('Swaps.Num() != 3', 'Swaps.Num() != 5'),
    ])
    pin(observe.OWNER, [('Candidate=C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Nozzle832/"));',
                         'Candidate=C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Nozzle832/")) || C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Cowl833/"));')])
    record = folder / "build.json"
    if not record.exists() or game.read(record)["sourceHashes"] != hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve("build"):
            observe.build(folder,809,isolated_sources=pins)
    report = game.read(record)
    exe = folder / report["binary"]
    assert report["hostRestored"] and report["sourceHashes"] == hashes and report["sha256"] == game.digest(exe)
    return exe


def mounted(assets):
    assert game.digest(BASE/"files.json") == game.read(PREV/"playable.json")["bundleSha256"]
    return packet(BASE, assets/"bundle", assets/"mounted")


def shoot(assets, height):
    binary, overlay = build(), mounted(assets)
    prior = PREV / "shipping/after" / str(height)
    reference = game.read(prior/"captures.json")
    base_inputs = game.read(prior/"inputs.json")
    assert base_inputs["mountedSHA256"] == game.digest(BASE/"files.json")
    assert all(game.digest(prior/n) == sha for n,sha in reference["images"].items())
    native = game.read(assets/"reopen.json")
    assert native == game.read(assets/"import.json") and set(native) == {"part_02478","part_02479","part_02484"}
    baseline_parts = reference["samples"][0]["meshParts"]
    assert set(native) <= baseline_parts.keys()
    pins = dict(mountedSHA256=game.digest(overlay/"files.json"), baseline=str(prior),
                baselineImages=reference["images"], seedSHA256=game.digest(SEED))
    assert pins["seedSHA256"] == base_inputs["seedSHA256"]

    def check(metrics):
        assert metrics["normalEntry"] and metrics["normalSessionUnchanged"] and metrics["passed"]
        assert [s["file"] for s in metrics["samples"]] == FRAMES
        for row, prev in zip(metrics["samples"],reference["samples"],strict=True):
            assert all(row[k] == prev[k] for k in ("file","camera","rotation","fov","external","exposure","vpWidth","vpHeight"))
            assert (row["vpWidth"],row["vpHeight"]) == (height*16//9,height)
            parts, old = row["meshParts"], prev["meshParts"]
            assert parts.keys() == old.keys()
            for key in parts:
                actual = parts[key]
                if key not in native:
                    assert actual == old[key], key
                    continue
                assert actual["mesh"] == f"/Game/K01Cowl833/Meshes/{key}.{key}"
                assert actual["visible"] and actual["collision"] == 0 and actual["triangles"] == native[key]["triangles"]
                assert {k:v.rsplit(".",1)[0] for k,v in actual["materials"].items()} == native[key]["bindings"]
                assert all(actual[k] == old[key][k] for k in ("location","rotation","scale"))

    folder = OUT / "shipping/after" / str(height)
    if not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=overlay,seed=SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=FRAMES,distribution_check=check)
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
    prepare_playable(build(),output=OUT,build_name="K01-Cowl-833-"+assets.name,
                     release_manifest=NORMAL/"static.json",overlay=mounted(assets))
    path = OUT / "playable.json"
    data = game.read(path)
    launcher = Path(data["workingDirectory"]) / launch.name
    if not launcher.exists():
        shutil.copy2(launch,launcher)
    save = Path(data["isolatedSave"])
    assert save.is_relative_to(launcher.parent) and save.stat().st_nlink == 1
    assert game.digest(launcher) == previous["launcherSha256"]
    game.write(path,dict(data,launcher=str(launcher),launcherSha256=previous["launcherSha256"],installedOnDesktop=False))
    print(launcher,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","after","playable","finish"))
    parser.add_argument("assets",nargs="?",type=Path)
    parser.add_argument("--height",choices=(720,1080),type=int)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    with background_scope(OUT,task="K01 MAIN833 private nozzle cowl"):
        if args.mode == "build":
            print(build(),flush=True)
        elif args.mode == "playable":
            playable(args.assets.resolve(strict=True))
        else:
            assert args.mode != "finish" or args.height is None
            for h in ([args.height] if args.height else (1080,720)):
                shoot(args.assets.resolve(strict=True),h)
            if args.mode == "finish":
                playable(args.assets.resolve(strict=True))
