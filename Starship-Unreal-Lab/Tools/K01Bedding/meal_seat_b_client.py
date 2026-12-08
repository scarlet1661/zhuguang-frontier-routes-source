"""Isolated B folding-seat upholstery, with the cabinet retained from the graphite-pull review."""
import argparse
import os
import shutil

from berth_fascia_client import BC, MAT, NORMAL, OUT as FASCIA, WEAVE
from galley_dining_b_finish_stage import stage
from galley_open_client import prepare_playable, RELEASE
from galley_upper_client import use_host_shell
from meal_handle_b_client import capture, shipping_binary
from service_wall_b3_client import background_scope
from service_wall_client import exterior, game


AREA = FASCIA.parent / "galley-dining-b"
OUT = AREA / "seat-b"
PREVIOUS = AREA / "handle-curve"


def stage_seat(output, cook_name, container):
    assets = game.read(output / "model/geometry.json")["assets"]
    assert set(assets) == {"part_00180"}
    assert assets["part_00180"]["bindings"]["mat_0023"] == MAT
    release = game.read(RELEASE)["hashes"]
    for owner in (FASCIA, WEAVE):
        for name, digest in game.read(owner / "bundle/files.json").items():
            assert release["WayfarerCandidate/Content/Paks/" + name] == digest
    published = {}
    for path, owner in ((MAT, FASCIA), (BC, FASCIA), (NORMAL, WEAVE)):
        rel = exterior.relative(path)
        source = owner / "native" / rel
        assert game.digest(source) == game.read(owner / "native-ready.json")[rel.as_posix()]
        published[path] = source
    return stage(AREA / "flush-cabinet", output, PREVIOUS / "mounted",
                 cook_name, container, published_dependencies=published)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "aisle", "playable"))
    parser.add_argument("--round", action="store_true", help="use the softer B2 front edge and corners")
    args = parser.parse_args()
    output = AREA / "seat-b-round" if args.round else OUT
    name = "K01MessSeatB2" if args.round else "K01MessSeatB"
    container = "z" * 55 + name + "_817_P"
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(output, task=name):
        if args.action == "stage":
            print(stage_seat(output, name, container), flush=True)
        elif args.action == "aisle":
            capture(720, previous=PREVIOUS, output=output)
        else:
            suffix = game.digest(output / "mounted/files.json")[:8]
            prefix = "K01-Mess-Seat-B2-" if args.round else "K01-Mess-Seat-B-"
            prepare_playable(shipping_binary(), output=output, build_name=prefix + suffix)
