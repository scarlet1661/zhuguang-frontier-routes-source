"""Review the graphite finger pull in the existing flush-cabinet Shipping client."""
import argparse
import os
import shutil

from PIL import Image

from galley_dining_b_finish_stage import stage
from galley_open_client import prepare_playable
from meal_flush_client import OUT as PREVIOUS, IMAGES, shipping_binary
from service_wall_b3_client import background_scope
from service_wall_client import exterior, game, SEED
from galley_upper_client import use_host_shell


OUT = PREVIOUS.parent / "handle-b"
PART = "part_01362"
BASE_COOK = "K01MessHandleB"
BASE_CONTAINER = "z" * 53 + "K01MessHandleB_815_P"


def stage_handle(previous=PREVIOUS, output=OUT, cook_name=BASE_COOK, container=BASE_CONTAINER):
    assets = game.read(output / "model/geometry.json")["assets"]
    assert set(assets) == {PART}
    assert assets[PART]["asset"] == "/Game/Wayfarer/Meshes/batch_006_part_01362"
    return stage(previous, output, previous / "mounted", cook_name, container)


def capture(height, previous=PREVIOUS, output=OUT):
    old = previous / "shipping" / str(height)
    before = game.read(old / "captures.json")
    binary = shipping_binary()
    assert before["clientSha256"] == game.digest(binary)
    assert game.digest(SEED) == game.read(old / "inputs.json")["seed"]
    folder = output / "shipping" / str(height)
    mounted = output / "mounted"
    pins = dict(bundle=game.digest(mounted / "files.json"), seed=game.digest(SEED),
                client=before["clientSha256"], reference=game.digest(old / "captures.json"))

    def check(metrics):
        assert all(metrics[key] for key in ("passed", "normalEntry", "normalSessionUnchanged",
                                            "actualBoundE", "cabinetReturned", "independentDoors"))
        assert metrics["samples"] == before["samples"], "Door angles or view changed"

    if not (folder / "captures.json").exists():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=mounted,
                     seed=SEED, height=height, base_version=809, fixed_step=True,
                     expected_images=list(IMAGES), distribution_check=check)
        game.write(folder / "inputs.json", pins)
    assert game.read(folder / "inputs.json") == pins
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[key] for key in
                                                     ("personalSaveAccessed", "nativeWindow", "osInput"))
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    after = game.read(folder / "captures.json")
    for name in IMAGES:
        assert game.digest(old / name) == before["images"][name]
        assert game.digest(folder / name) == after["images"][name]
        with Image.open(folder / name) as frame:
            assert frame.size == (height * 16 // 9, height)
    print(folder, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "capture", "playable"))
    cli.add_argument("height", type=int, nargs="?", choices=(720, 1080), default=720)
    cli.add_argument("--curve", action="store_true", help="review the continuous bowl over the B revision")
    args = cli.parse_args()
    previous, output = PREVIOUS, OUT
    name, container = BASE_COOK, BASE_CONTAINER
    if args.curve:
        previous, output = OUT, OUT.parent / "handle-curve"
        name, container = "K01MessHandleCurve", "z" * 54 + "K01MessHandleCurve_816_P"
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(output, task=name):
        if args.action == "stage":
            print(stage_handle(previous, output, name, container), flush=True)
        elif args.action == "capture":
            capture(args.height, previous, output)
        else:
            suffix = game.digest(output / "mounted/files.json")[:8]
            prefix = "K01-Mess-Handle-Curve-" if args.curve else "K01-Mess-Handle-B-"
            prepare_playable(shipping_binary(), output=output, build_name=prefix + suffix)
