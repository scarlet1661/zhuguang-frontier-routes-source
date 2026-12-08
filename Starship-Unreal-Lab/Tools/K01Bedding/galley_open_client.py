"""Capture both appliance doors in an isolated Shipping client and assemble the playable copy."""
import argparse
import os
from pathlib import Path
import shutil

from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope
from service_wall_client import LAB, SEED, STUDY, exterior, game
from Workflow.restore_retired_files import program_source


BASE = STUDY / "galley-dining-b"
OUT = BASE / "open-doors"
RELEASE = LAB / "Automation/Evidence/K01Galley809/normal/static.json"
IMAGES = ("galley-closed.png", "galley-open.png", "fridge-open.png", "oven-open.png")


def shipping_binary():
    build_path = OUT / "runtime/observer-final/build.json"
    build = game.read(build_path)
    binary = build_path.parent / build["binary"]
    assert build["hostRestored"] and game.digest(binary) == build["sha256"]
    return binary


def capture(height):
    binary = shipping_binary()
    mounted = OUT / "mounted"
    folder = OUT / "shipping" / str(height)
    pins = {"client": game.digest(binary), "bundle": game.digest(mounted / "files.json"),
            "baseline": game.digest(RELEASE), "seed": game.digest(SEED)}

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        assert metrics["bothDoorsReturned"] and metrics["independentDoors"] and metrics["actualBoundE"]
        assert [row["file"] for row in metrics["samples"]] == list(IMAGES)
        closed, opened = metrics["samples"][:2]
        for key in ("cameraLocal", "targetLocal", "fov"):
            assert closed[key] == opened[key]
        assert opened["cameraLocal"] == "X=-61.000 Y=32.000 Z=141.000" and opened["fov"] == 76
        assert abs(closed["fridgeDeg"]) < .1 and abs(closed["ovenDeg"]) < .1
        assert abs(abs(opened["fridgeDeg"]) - 88) < .2 and abs(abs(opened["ovenDeg"]) - 87) < .2
        assert not closed["fridgeLightVisible"] and opened["fridgeLightVisible"]

    if not (folder / "captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=mounted,
                     seed=SEED, height=height, base_version=809, fixed_step=True,
                     expected_images=list(IMAGES), distribution_check=check)
        game.write(folder / "inputs.json", pins)
    assert game.read(folder / "inputs.json") == pins
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safe = game.read(folder / "client-safety.json")
    assert safe["exitCode"] == safe["windows"] == safe["endpoints"] == 0
    ledger = game.read(folder / "captures.json")
    assert all(game.digest(folder / name) == sha for name, sha in ledger["images"].items())
    print(folder, flush=True)


def prepare_playable(binary=None, *, output=OUT, build_name="K01-Galley-Doors-Preview",
                     release_manifest=RELEASE, overlay=None, shipping_symbols=None):
    """Share immutable cooked bytes, keep executable, user settings, and save independent."""
    binary = binary or shipping_binary()
    mounted = overlay if overlay is not None else output / "mounted"
    contents = game.read(mounted / "files.json")
    release = game.read(release_manifest)
    base = Path(release["root"]).resolve(strict=True)
    exe_rel = Path(release["exe"]).relative_to(base)
    root = (LAB / "Builds" / build_name).resolve()
    assert root.parent == (LAB/"Builds").resolve() and root != base
    receipt = output / "playable.json"
    prior = game.read(receipt) if receipt.is_file() else None
    seed_save = BASE / "shipping/finish/720/campaign-unreal.json"
    envelope = game.read(seed_save)
    assert envelope["engine"] == "unreal" and envelope["blake3"] and envelope["payload"]
    root.mkdir(exist_ok=True)

    def install(source, relative, sha, share=False):
        dest = (root / relative).resolve()
        assert dest.is_relative_to(root) and game.digest(source) == sha
        if dest.is_file():
            existing = game.digest(dest)
            if existing == sha:
                return
            assert relative == exe_rel and prior and existing == prior["binarySha256"]
            assert dest.stat().st_nlink == 1
            replacement = dest.with_suffix(".exe.updating")
            shutil.copy2(source, replacement)
            assert game.digest(replacement) == sha
            os.replace(replacement, dest)
            return
        dest.parent.mkdir(parents=True,exist_ok=True)
        if share:
            os.link(source,dest)
        else:
            shutil.copy2(source,dest)

    for name, sha in release["hashes"].items():
        rel = Path(name)
        assert not rel.is_absolute() and ".." not in rel.parts
        assert not {"playerdata","userdata","saved"}.intersection(p.lower() for p in rel.parts)
        if len(rel.parts) == 1:
            continue
        # Runtime previews only need debug symbols when the caller supplies a matching PDB.
        if rel == exe_rel.with_suffix(".pdb") and shipping_symbols is None:
            continue
        if rel == exe_rel:
            install(binary, rel, game.digest(binary))
        else:
            source = shipping_symbols if shipping_symbols is not None and rel == exe_rel.with_suffix(".pdb") else program_source(base, base / rel, sha)
            install(source, rel, sha, rel.suffix.lower() in (".pak",".ucas",".utoc",".dll",".bin"))
    for name, sha in contents.items():
        assert name == Path(name).name
        install(program_source(mounted, mounted/name, sha), Path("WayfarerCandidate/Content/Paks")/name, sha, True)
    # Packaging selects this project-local location when the desktop-profile flag is absent.
    save = root / "WayfarerCandidate/PlayerData/campaign-unreal.json"
    save.parent.mkdir(parents=True,exist_ok=True)
    if not save.exists():
        shutil.copy2(seed_save,save)
        assert game.digest(save) == game.digest(seed_save)
    profile = root / "PreviewUser"
    profile.mkdir(exist_ok=True)
    assert root.is_relative_to(LAB / "Builds") and (root / exe_rel).is_file()
    game.write(receipt, dict(executable=str(root/exe_rel), workingDirectory=str(root),
               arguments=f'-NoEpicPortal -windowed -ResX=1280 -ResY=720 -UserDir="{profile}"',
               binarySha256=game.digest(binary), bundleSha256=game.digest(mounted/"files.json"),
               isolatedSave=str(save), initialSaveSha256=game.digest(seed_save)))
    print(root, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "playable"))
    parser.add_argument("height", nargs="?", type=int, choices=(720,1080),default=720)
    args = parser.parse_args()
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    if args.action == "capture":
        with background_scope(OUT, task="K01 isolated interactive fridge and oven"):
            capture(args.height)
    else:
        prepare_playable()
