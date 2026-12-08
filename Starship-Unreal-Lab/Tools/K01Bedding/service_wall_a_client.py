"""Stage the flush galley panels and photograph the same two B4 clock-fit views."""
import argparse
from pathlib import Path

from service_wall_b3_client import OUT as B3, background_scope, packet
from service_wall_client import VIEWS, SEED, exterior, game, stage_meshes


BASE = B3.parent / "b4-continuous-liner" / "r1-clock-fit"
OUT = B3.parent / "a1-flush-panels"
PATCH = "z" * 29 + "K01GalleyFlushA_795_P"
CASES = {
    "galley": (VIEWS["galley"][0], "galley.png"),
    "oblique": (B3 / "oblique-camera/observer", "bend-oblique.png"),
}


def stage():
    assets = game.read(OUT / "geometry.json")["assets"]
    assert set(assets) == {f"part_{n:05}" for n in (198, 199, 200, 2374, 2377, 2380)}, assets.keys()
    files = {p.stem for p in (OUT / "fbx").glob("*.fbx")}
    assert files == {Path(asset["asset"]).name for asset in assets.values()}, files
    stage_meshes(OUT, "K01GalleyFlushACook", PATCH)


def capture(view, overlay):
    observer, image = CASES[view]
    before = BASE / "shipping" / view / "720"
    baseline = game.read(before / "captures.json")
    build = game.read(observer / "build.json")
    binary = observer / build["binary"]
    assert build["hostRestored"] and game.digest(binary) == build["sha256"] == baseline["clientSha256"]
    assert game.digest(before / image) == baseline["images"][image]
    folder = OUT / "shipping" / view / "720"

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for old, new in zip(baseline["samples"], metrics["samples"], strict=True):
            for key in ("file", "cameraLocal", "rotation", "targetLocal", "fov", "seated", "visible", "lockerParts"):
                if key in old:
                    assert new[key] == old[key], (view, key)

    if not (folder / "captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=overlay,
                     seed=SEED, base_version=786, height=720, fixed_step=True,
                     expected_images=list(baseline["images"]), distribution_check=check)
    check(game.read(folder / "phase-110.json")["presentationMetrics"])
    receipt = game.read(folder / "captures.json")
    assert receipt["testOnly"] and receipt["clientSha256"] == build["sha256"]
    assert game.digest(folder / image) == receipt["images"][image]
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    print(folder / image, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "photo", "all"))
    parser.add_argument("views", nargs="*", metavar="galley|oblique")
    args = parser.parse_args()
    if any(view not in CASES for view in args.views):
        parser.error("unknown view")
    with background_scope(OUT, task="K01 galley flush-panel isolated client"):
        exterior.observe_stop_request()
        if args.action in ("stage", "all"):
            stage()
        if args.action in ("photo", "all"):
            overlay = packet(BASE / "mounted", OUT / "bundle", OUT / "mounted")
            for view in args.views or CASES:
                capture(view, overlay)


if __name__ == "__main__":
    main()
