"""Review just the draining wing in the existing galley Shipping camera clients."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from GalleySinkA.client import BASE as DRINK, SEED, combined_bundle, exterior, game, stage_meshes
from GalleyCounterDoors.review import camera_pair

BASE = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets/closed-detail"
OUT = BASE.parent / "flush-drainboard"
PART = "part_00167"


def photograph(height, observer, original, packet, changed, *, output=OUT, required_at_1080=(PART,)):
    build = game.read(observer / "build.json")
    exe = observer / build["binary"]
    ref = game.read(original / "captures.json")
    assert game.digest(exe) == build["sha256"] == ref["clientSha256"]
    current = output / "shipping" / str(height)
    if not (current / "captures.json").exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725", binary=exe, folder=current, height=height,
                     bundle_dir=packet, seed=SEED, base_version=755, fixed_step=True,
                     expected_images=list(ref["images"]))
    pair = camera_pair(original, current)
    previous = {row["file"]: row for row in ref["samples"]}
    for sample in game.read(current / "captures.json")["samples"]:
        expected = previous[sample["file"]]["lockerParts"].copy()
        observed = expected.keys() & changed.keys()
        for key in observed:
            assert sample["visible"][key]
            expected[key] = changed[key]
        if height == 1080:
            assert set(required_at_1080) <= observed
        assert sample["lockerParts"] == expected
    return pair


def main():
    shape = game.read(OUT / "geometry.json")
    assert set(shape["assets"]) == {PART}
    stage_meshes(OUT, "K01GalleyDrainboardFitCook", "zzzzzzzzzzzzzzzzzzK01GalleyDrainboardFit_766_P")
    native = game.read(OUT / "native-reopen.json")
    tris = shape["assets"][PART]["triangles"]
    assert native == game.read(OUT / "native-import.json")
    assert list(native) == [PART] and sum(native[PART]["lods"][0]["counts"]) == tris
    packet = combined_bundle(OUT, BASE)
    photos = {}
    for height, observer, original in (
            (720, DRINK / "observer", BASE / "shipping/720"),
            (1080, BASE / "detail-camera/observer", BASE / "detail-camera/after/1080")):
        photos[str(height)] = photograph(height, observer, original, packet, {PART: tris})
        print("Shipping", height, photos[str(height)]["afterImages"], flush=True)
    game.write(OUT / "photo-review.json", {"testOnly": True, "desktopInstalled": False,
               "mesh": PART, "triangles": tris, "fit": shape["fitMeasurements"], "photos": photos})


if __name__ == "__main__":
    main()
