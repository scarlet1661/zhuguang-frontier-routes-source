"""Matched front-quarter photographs of the folding chair in the isolated mess."""
import argparse
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

import dining_b_camera as mess


BASE = mess.OUT
OUT = BASE / "seat-b/front-camera"
VIEW = ("cushion-front.png", (190, 108, 77), (226, 169, 50), 56)


def build():
    mess.OUT = OUT
    mess.VIEWS = (VIEW,)
    return mess.camera.observer(prepared=mess.prepare(), output=OUT)


def compare_fabric(frame):
    old = BASE / "seat-b-round/front-camera/after/1080" / frame.name
    assert mess.game.digest(old) == mess.game.read(old.parent / "captures.json")["images"][frame.name]
    rect = (900, 525, 1480, 905)
    sheet = Image.new("RGB", (1220, 442), "#1c2224")
    pen = ImageDraw.Draw(sheet)
    face = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 21)
    for x, name, source in ((20, "B2 原织物", old), (620, "B2 细斜纹", frame)):
        pen.text((x, 9), name, font=face, fill="#f0eee5")
        with Image.open(source) as full:
            assert full.size == (1920, 1080)
            sheet.paste(full.crop(rect), (x, 44))
    sheet.save(frame.parents[2] / "weave-before-after.png")


def photograph(state):
    game = mess.game
    models = {"before": "handle-curve", "after": "seat-b", "round": "seat-b-round", "fine": "seat-b-fine"}
    model = BASE / models[state]
    mounted = model / "mounted"
    folder = OUT / "before/1080" if state == "before" else model / "front-camera/after/1080"
    report = game.read(OUT / "observer/build.json")
    binary = OUT / "observer" / report["binary"]
    assert report["hostRestored"] and game.digest(binary) == report["sha256"]
    inputs = dict(native=report["sha256"], overlay=game.digest(mounted / "files.json"),
                  release=game.digest(mess.RELEASE), seed=game.digest(mess.SEED))

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        sample, = metrics["samples"]
        name, eye, _, fov = VIEW
        assert sample["file"] == name and sample["fov"] == fov
        assert sample["cameraLocal"] == "X=%.3f Y=%.3f Z=%.3f" % eye
        assert sample["visible"]["part_00180"] and not sample["seated"]
        if state != "before":
            old, = game.read(OUT / "before/1080/captures.json")["samples"]
            assert all(old[k] == sample[k] for k in ("file", "cameraLocal", "rotation", "fov"))
            if state == "fine":
                previous, = game.read(BASE / "seat-b-round/front-camera/after/1080/captures.json")["samples"]
                assert sample == previous
            else:
                asset = game.read(model / "model/geometry.json")["assets"]["part_00180"]
                assert sample["lockerParts"]["part_00180"] == asset["triangles"]

    if not (folder / "captures.json").is_file():
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=mounted,
                     height=1080, base_version=809, seed=mess.SEED, fixed_step=True,
                     expected_images=[VIEW[0]], distribution_check=check)
        game.write(folder / "inputs.json", inputs)
    assert game.read(folder / "inputs.json") == inputs
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed", "nativeWindow", "osInput"))
    safe = game.read(folder / "client-safety.json")
    assert safe["windows"] == safe["endpoints"] == safe["exitCode"] == 0
    frame = folder / VIEW[0]
    assert game.digest(frame) == game.read(folder / "captures.json")["images"][frame.name]
    if state == "fine":
        compare_fabric(frame)
    return frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("build", "before", "after", "round", "fine"))
    phase = parser.parse_args().phase
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    mess.use_host_shell()
    with mess.background_scope(OUT, task="K01 folded-seat front-quarter Shipping camera"):
        print(build() if phase == "build" else photograph(phase), flush=True)
