"""Cook the B3 delta and capture a matched ordinary Shipping view on R2."""
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime
import os
import sys

from service_wall_client import game, exterior, stage_meshes, SEED, VIEWS, OUT as WALL

OUT = WALL / "b3-long-sweep"
PREVIOUS = WALL / "mounted-after-r2"


@contextmanager
def background_scope(evidence_dir=None, *, task="K01 B3 isolated client"):
    """Apply the user's B3 background policy only in this runner process."""
    guard = game.guard.guard
    original = guard.require_no_authorization
    separate = {}
    def owned_check(snapshot, output, owned_pid=None):
        owned = {}
        roots = {os.getpid()}
        if owned_pid:
            roots.add(owned_pid)
        for pid, name in snapshot.items():
            if name != "consent.exe":
                continue
            ancestors = set()
            current = pid
            while current and current not in ancestors:
                ancestors.add(current)
                current = guard._last_process_metadata.get(current, {}).get("parent")
            if roots.intersection(ancestors):
                owned[pid] = name
            elif pid not in separate:
                separate[pid] = datetime.now().astimezone().isoformat()
        if owned:
            original(owned, output, owned_pid)
    guard.require_no_authorization = owned_check
    try:
        yield
    finally:
        guard.require_no_authorization = original
        folder = OUT if evidence_dir is None else Path(evidence_dir)
        folder.mkdir(parents=True, exist_ok=True)
        game.write(folder / f"background-scope-{os.getpid()}.json", {
            "task": task, "normalTokenAndHiddenLaunchChecks": "native runner",
            "unrelatedConsentFirstSeen": separate, "osWindowOrConfirmationInteraction": False})


def packet(previous=PREVIOUS, extra=OUT/"bundle", final=OUT/"mounted"):
    from Workflow.restore_retired_files import program_source
    final.mkdir(exist_ok=True)
    merged = {}
    for folder in (previous, extra):
        for name, sha in game.read(folder / "files.json").items():
            assert Path(name).name == name and name not in merged
            source = program_source(folder, folder / name, sha)
            assert game.digest(source) == sha
            dest = final / name
            if not dest.exists():
                os.link(source, dest)
            assert game.digest(dest) == sha
            merged[name] = sha
    game.write(final / "files.json", merged)
    return final


def photograph(view):
    observer = VIEWS[view][0]
    source = WALL / "shipping" / view / "after-r2/720"
    ref = game.read(source / "captures.json")
    build = game.read(observer / "build.json")
    assert ref["clientSha256"] == build["sha256"] == game.digest(observer/build["binary"])
    target = OUT / "shipping" / view / "720"
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        for row, old in zip(m["samples"], ref["samples"], strict=True):
            for key in ("file","cameraLocal","targetLocal","rotation","fov",
                        "fabric","partTriangles","visible","lockerParts"):
                if key in old:
                    assert row[key] == old[key], (view,key)
    if not (target / "captures.json").is_file():
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"capture-authorization.json",0)
        game.capture("Distribution725", binary=observer/build["binary"], folder=target,
                     bundle_dir=packet(), seed=SEED, base_version=786, height=720,
                     fixed_step=True, expected_images=list(ref["images"]), distribution_check=check)
    check(game.read(target / "phase-110.json")["presentationMetrics"])
    safe=game.read(target / "client-safety.json")
    assert safe["exitCode"] == safe["windows"] == safe["endpoints"] == 0
    return target


def stage():
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"native-authorization.json",0)
    stage_meshes(OUT, "K01LivingWallB3Cook","zzzzzzzzzzzzzzzzzzzzzzzzzzzK01LivingWallB3_792_P")


def oblique(observer, filename):
    info = game.read(observer/"build.json")
    binary = observer/info["binary"]
    assert game.digest(binary) == info["sha256"] and info["hostRestored"]
    rows = []
    for variant, overlay in (("before",PREVIOUS),("after",packet())):
        target = OUT/"shipping"/"oblique"/variant/"720"
        if not (target/"captures.json").is_file():
            exterior.observe_stop_request()
            game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"capture-authorization.json",0)
            def check(m):
                assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
                assert [s["file"] for s in m["samples"]] == [filename]
            game.capture("Distribution725",binary=binary,folder=target,bundle_dir=overlay,
                         height=720,seed=SEED,base_version=786,fixed_step=True,
                         expected_images=[filename],distribution_check=check)
        receipt = game.read(target/"captures.json")
        assert receipt["clientSha256"]==info["sha256"] and game.digest(target/filename)==receipt["images"][filename]
        safe=game.read(target/"client-safety.json")
        assert safe["exitCode"] == safe["windows"] == safe["endpoints"] == 0
        rows.append(receipt["samples"][0])
    for key in ("file","cameraLocal","rotation","fov","targetLocal"):
        if key in rows[0]:
            assert rows[0][key]==rows[1][key],key
    print("Oblique",rows[0]["cameraLocal"],rows[0]["fov"],filename,flush=True)


def main():
    exterior.observe_stop_request()
    action = sys.argv[1]
    if action in ("stage", "stage-galley"):
        stage()
    if action == "stage-galley":
        print(photograph("galley"), flush=True)
    if action == "photo":
        print(photograph(sys.argv[2]), flush=True)
    if action == "oblique":
        oblique(Path(sys.argv[2]).resolve(), sys.argv[3])


if __name__ == "__main__":
    with background_scope():
        main()
