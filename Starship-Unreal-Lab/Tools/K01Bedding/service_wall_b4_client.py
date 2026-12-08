"""Import the one B4 sheet and photograph it from the two approved B3 cameras."""
from pathlib import Path
import sys

from service_wall_client import game, exterior, SEED, VIEWS, stage_meshes
from service_wall_b3_client import OUT as B3, background_scope, packet

OUT = B3.parent/"b4-continuous-liner"
CLOCK_FIT = "--clock-fit" in sys.argv
if CLOCK_FIT:
    OUT = OUT/"r1-clock-fit"
CASES = {
    "galley": (VIEWS["galley"][0], B3/"shipping/galley/720"),
    "oblique": (B3/"oblique-camera/observer", B3/"shipping/oblique/after/720"),
}


def capture(view, overlay):
    observer, before = CASES[view]
    info = game.read(observer/"build.json")
    original = game.read(before/"captures.json")
    binary = observer/info["binary"]
    assert info["hostRestored"] and info["sha256"] == original["clientSha256"] == game.digest(binary)
    target = OUT/"shipping"/view/"720"
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for old, current in zip(original["samples"], metrics["samples"], strict=True):
            for key in ("file","cameraLocal","rotation","targetLocal","fov","seated","visible","lockerParts"):
                if key in old:
                    assert current[key] == old[key], (view, key)
    if not (target/"captures.json").exists():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=target, bundle_dir=overlay, seed=SEED,
                     base_version=786, height=720, fixed_step=True,
                     expected_images=list(original["images"]), distribution_check=check)
    receipt = game.read(target/"captures.json")
    assert receipt["testOnly"] and receipt["clientSha256"] == original["clientSha256"]
    check(game.read(target/"phase-110.json")["presentationMetrics"])
    for name, sha in receipt["images"].items():
        assert game.digest(target/name) == sha and game.digest(before/name) == original["images"][name]
    safe = game.read(target/"client-safety.json")
    assert safe["exitCode"] == safe["windows"] == safe["endpoints"] == 0
    return target


def main():
    exterior.observe_stop_request()
    mode = sys.argv[1]
    if mode in ("stage", "all"):
        if CLOCK_FIT:
            stage_meshes(OUT, "K01LivingWallB4ClockCook", "zzzzzzzzzzzzzzzzzzzzzzzzzzzzK01LivingWallB4Clock_794_P")
        else:
            stage_meshes(OUT, "K01LivingWallB4Cook", "zzzzzzzzzzzzzzzzzzzzzzzzzzzzK01LivingWallB4_793_P")
    if mode in ("photo","all"):
        overlay = packet(B3/"mounted", OUT/"bundle", OUT/"mounted")
        for view in [v for v in sys.argv[2:] if v != "--clock-fit"] or CASES:
            print(view,capture(view, overlay), flush=True)


if __name__ == "__main__":
    with background_scope(OUT, task="K01 B4 backsplash isolated client"):
        main()
