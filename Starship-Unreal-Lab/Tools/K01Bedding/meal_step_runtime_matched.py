"""Photograph the closed flush mess cabinet through the exact original Shipping camera."""
import os
import shutil

import numpy as np
from PIL import Image
from dining_b_camera import OUT as BASE, RELEASE, SEED, VIEWS, game, use_host_shell, background_scope

OUT = BASE / "flush-cabinet"
FOLDER = OUT / "matched/720"
BEFORE = BASE / "shipping/finish/720"


def landmarks(before, after):
    old = np.asarray(Image.open(before).convert("L"), dtype=np.float32)
    new = np.asarray(Image.open(after).convert("L"), dtype=np.float32)
    assert old.shape == new.shape == (720, 1280)
    rows = {}
    for name, (x, y, width, height) in {
        "monitor_left_bezel": (526, 96, 35, 65),
        "rear_wall_vents": (366, 164, 110, 82),
        "right_door_frame": (1090, 347, 138, 92),
    }.items():
        sample = old[y:y + height, x:x + width]
        a = sample - sample.mean()
        an = np.linalg.norm(a)
        def ncc(dx, dy):
            test = new[y + dy:y + dy + height, x + dx:x + dx + width]
            b = test - test.mean()
            return float(np.sum(a * b) / (an * np.linalg.norm(b)))
        score, best_x, best_y = max((ncc(dx, dy), dx, dy) for dx in range(-6, 7) for dy in range(-6, 7))
        rows[name] = {"originalRectXYWH": [x, y, width, height], "dx": best_x, "dy": best_y,
                      "normalizedCorrelation": round(score, 6)}
    return rows


def run():
    stock = game.read(BEFORE / "captures.json")
    orig_inputs = game.read(BEFORE / "inputs.json")
    observer = BASE / "observer"
    binary_data = game.read(observer / "build.json")
    binary = observer / binary_data["binary"]
    assert game.digest(binary) == orig_inputs["native"] == binary_data["sha256"] == stock["clientSha256"]
    assert game.digest(SEED) == orig_inputs["seed"] and game.digest(RELEASE) == orig_inputs["base"]
    assert game.digest(BEFORE / "meal.png") == stock["images"]["meal.png"]
    bundle = OUT / "mounted"
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for original, now in zip(stock["samples"], metrics["samples"], strict=True):
            assert all(original[k] == now[k] for k in ("file","fov","cameraLocal","rotation","seated"))
            assert now["visible"]["part_00180"]
    if not (FOLDER / "captures.json").is_file():
        game.capture("Distribution725", binary=binary, folder=FOLDER, bundle_dir=bundle, height=720,
                     base_version=809, seed=SEED, fixed_step=True, distribution_check=check,
                     expected_images=[row[0] for row in VIEWS])
    phase = game.read(FOLDER / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safety = game.read(FOLDER / "client-safety.json")
    assert safety["windows"] == safety["endpoints"] == safety["exitCode"] == 0
    frames = game.read(FOLDER / "captures.json")
    assert frames["clientSha256"] == binary_data["sha256"] and game.digest(FOLDER / "meal.png") == frames["images"]["meal.png"]
    matches = landmarks(BEFORE / "meal.png", FOLDER / "meal.png")
    ok = all(abs(m["dx"]) <= 1 and abs(m["dy"]) <= 1 and m["normalizedCorrelation"] > .97 for m in matches.values())
    report = {"matched": ok, "beforePhoto": str(BEFORE / "meal.png"), "beforeSHA256": stock["images"]["meal.png"],
              "afterPhoto": str(FOLDER / "meal.png"), "afterSHA256": frames["images"]["meal.png"],
              "shippingObserverSHA256": frames["clientSha256"], "seedSHA256": orig_inputs["seed"],
              "baseSHA256": orig_inputs["base"], "mountedSHA256": game.digest(bundle / "files.json"),
              "camera": {k: frames["samples"][1][k] for k in ("fov","cameraLocal","rotation")},
              "fixedLandmarks": matches, "normalSessionUnchanged": True}
    game.write(FOLDER / "matched-receipt.json", report)
    print(report, flush=True)
    assert ok, matches


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="K01 original mess observer matched after photograph"):
        run()
