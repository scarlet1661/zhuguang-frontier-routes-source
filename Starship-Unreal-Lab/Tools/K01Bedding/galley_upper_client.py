"""Ordinary isolated Shipping review of the overhead locker from the aisle and clock side."""
import argparse
import os
from pathlib import Path
import subprocess

from service_wall_client import VIEWS, SEED, STUDY, exterior, game
from service_wall_b3_client import background_scope, packet
from galley_upper_signs_stage import stage
import upper_locker_camera

OUT = STUDY / "galley-upper-locker-a"
BASE = STUDY / "living-service-wall-b" / "a1-flush-panels"


def use_host_shell():
    exe = os.environ.get("WF_AUDIT_POWERSHELL")
    if not exe:
        return
    shell = Path(exe).resolve(strict=True)
    assert shell.name.lower() == "pwsh.exe"
    def idle(host):
        query = ("Get-CimInstance Win32_Process -ErrorAction Stop | "
                 "Where-Object {$_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe',"
                 "'dotnet.exe','WayfarerCandidate-Win64-Shipping.exe')} | "
                 "Select-Object -ExpandProperty CommandLine")
        result = subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", query],
                                check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        assert str(host).casefold() not in result.stdout.decode("utf-8", errors="replace").casefold(), "Isolated host in use"
    game.guard.idle = idle


def photograph(view, variant):
    folder = OUT / "shipping" / view / variant / "720"
    old_galley = BASE / "shipping/galley/720"
    if view == "galley":
        reference = game.read(old_galley / "captures.json")
        build_dir = VIEWS["galley"][0]
        images = list(reference["images"])
    else:
        build_dir = OUT / "oblique-camera/observer"
        images = ["upper-locker.png"]
        old = OUT / "shipping/oblique/before/720/captures.json"
        reference = game.read(old) if variant == "after" else None

    observer = game.read(build_dir / "build.json")
    binary = build_dir / observer["binary"]
    assert observer["hostRestored"] and game.digest(binary) == observer["sha256"]
    if reference:
        assert reference["clientSha256"] == observer["sha256"]
    overlay = BASE / "mounted"
    if variant == "after":
        overlay = packet(overlay, OUT / "bundle", OUT / "mounted")
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        if reference:
            for old_row, row in zip(reference["samples"], metrics["samples"], strict=True):
                for key in ("file", "cameraLocal", "targetLocal", "rotation", "fov", "seated", "visible", "lockerParts"):
                    if key in old_row:
                        assert row[key] == old_row[key], (view, key)
        else:
            assert [r["file"] for r in metrics["samples"]] == images
    pins = dict(observer=observer["sha256"], overlay=game.digest(overlay / "files.json"), seed=game.digest(SEED))
    if not (folder / "captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=overlay,
                     seed=SEED, base_version=786, height=720, fixed_step=True,
                     expected_images=images, distribution_check=check)
        game.write(folder / "upper-inputs.json", pins)
    assert game.read(folder / "upper-inputs.json") == pins
    receipt = game.read(folder / "captures.json")
    assert receipt["testOnly"] and receipt["clientSha256"] == observer["sha256"]
    check(game.read(folder / "phase-110.json")["presentationMetrics"])
    assert all(game.digest(folder / p) == sha for p, sha in receipt["images"].items())
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    print(folder, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("before", "stage", "photo", "all"))
    action = parser.parse_args().action
    use_host_shell()
    with background_scope(OUT, task="K01 upper galley isolated client"):
        if action in ("before", "all"):
            upper_locker_camera.observer()
            photograph("oblique", "before")
        if action in ("stage", "all"):
            stage(OUT, "K01UpperLockerACook", "z" * 30 + "K01UpperLockerA_796_P")
        if action in ("photo", "all"):
            photograph("galley", "after")
            photograph("oblique", "after")


if __name__ == "__main__":
    main()
