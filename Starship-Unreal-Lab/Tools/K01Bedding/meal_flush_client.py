"""Exercise the normal mess-cabinet interaction and preserve camera-matched Shipping photos."""
import argparse
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

from galley_open_client import BASE, RELEASE, SEED, background_scope, exterior, game, prepare_playable, use_host_shell


OUT = BASE / "flush-cabinet"
IMAGES = ("meal-closed.png", "joint.png", "cabinet-open.png", "meal-open.png")


def shipping_binary():
    folder = OUT / "runtime/observer"
    build = game.read(folder / "build.json")
    binary = folder / build["binary"]
    assert build["hostRestored"] and game.digest(binary) == build["sha256"]
    return binary


def original(height):
    folder = BASE / "shipping/finish" / str(height)
    ledger = game.read(folder / "captures.json")
    path = folder / "meal.png"
    assert game.digest(path) == ledger["images"][path.name]
    pose = next(row for row in ledger["samples"] if row["file"] == path.name)
    return path, pose


def capture(height):
    binary = shipping_binary()
    mounted = OUT / "mounted"
    folder = OUT / "shipping" / str(height)
    before, old_pose = original(height)
    pins = {"client": game.digest(binary), "bundle": game.digest(mounted / "files.json"),
            "baseline": game.digest(RELEASE), "seed": game.digest(SEED), "before": game.digest(before)}

    def check(metrics):
        assert all(metrics[key] for key in ("passed", "normalEntry", "normalSessionUnchanged",
                                            "actualBoundE", "cabinetReturned", "independentDoors"))
        poses = metrics["samples"]
        assert [row["file"] for row in poses] == list(IMAGES)
        for key in ("cameraLocal", "rotation", "fov"):
            assert poses[0][key] == poses[-1][key] == old_pose[key], (key, poses[0][key], old_pose[key])
        for index, angle in enumerate((0, 0, 84, 84)):
            assert abs(abs(poses[index]["cabinetDeg"]) - angle) < .2

    if not (folder / "captures.json").is_file():
        exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=mounted,
                     seed=SEED, height=height, base_version=809, fixed_step=True,
                     expected_images=list(IMAGES), distribution_check=check)
        game.write(folder / "inputs.json", pins)
    assert game.read(folder / "inputs.json") == pins
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed", "nativeWindow", "osInput"))
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    ledger = game.read(folder / "captures.json")
    assert ledger["clientSha256"] == pins["client"]
    for name in IMAGES:
        assert game.digest(folder / name) == ledger["images"][name]
        with Image.open(folder / name) as frame:
            assert frame.size == (height * 16 // 9, height)
    print(folder, flush=True)


def review():
    folder = OUT / "review"
    folder.mkdir(exist_ok=True)
    shots = {}
    for height in (720, 1080):
        capture(height)
        after = OUT / "shipping" / str(height)
        before, old_pose = original(height)
        poses = game.read(after / "phase-110.json")["presentationMetrics"]["samples"]
        shots[str(height)] = {
            "before": {"original": str(before), "sha256": game.digest(before),
                       "camera": {key: old_pose[key] for key in ("cameraLocal", "rotation", "fov")}},
            "after": [dict(pose, original=str(after / pose["file"]), sha256=game.digest(after / pose["file"]))
                      for pose in poses]}
    matched = OUT / "matched/720/meal.png"
    match_ledger = game.read(matched.parent / "captures.json")
    assert game.digest(matched) == match_ledger["images"][matched.name]
    source, pose_before = original(720)
    pose_after = next(row for row in match_ledger["samples"] if row["file"] == matched.name)
    for key in ("cameraLocal", "rotation", "fov"):
        assert pose_before[key] == pose_after[key]
    board = Image.new("RGB", (1280, 1512), "#252827")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 23)
    for idx, (name, path) in enumerate((("改前", source), ("同高平接 · 固定餐柜", matched))):
        draw.text((18, idx * 756 + 2), name + "    红隼餐位 · 同机位 720p", font=font, fill="white")
        with Image.open(path) as frame:
            board.paste(frame.convert("RGB"), (0, idx * 756 + 36))
    board.save(folder / "meal-before-after.jpg", quality=94, subsampling=0)
    game.write(folder / "originals.json", {"desktopInstalled": False, "shots": shots,
               "matched720": {"before": str(source), "after": str(matched), "beforeSha256": game.digest(source),
                              "afterSha256": game.digest(matched), "cameraObserver": match_ledger["clientSha256"]}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "review", "playable"))
    parser.add_argument("height", type=int, choices=(720, 1080), nargs="?", default=720)
    args = parser.parse_args()
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    if args.action == "capture":
        with background_scope(OUT, task="K01 flush mess cabinet"):
            capture(args.height)
    elif args.action == "playable":
        tag = game.digest(OUT / "mounted/files.json")[:8]
        prepare_playable(shipping_binary(), output=OUT, build_name="K01-Mess-Flush-Cabinet-" + tag)
    else:
        review()
