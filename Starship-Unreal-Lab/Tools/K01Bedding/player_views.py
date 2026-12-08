"""Photograph the selected K-01 bunk from the aisle and the pillow side."""
from pathlib import Path
import sys


LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools/CabinLockers760"))
import observe as cameras


BED = LAB / "Automation/Evidence/K01BeddingStudy/turned-back-b"
OUTPUT = BED / "player-views"
POSES = (
    ("aisle-toward-bunk", (0, 15, 160), (210, -234, 98)),
    ("blanket-fold", (215, -99, 150), (174, -235, 83)),
)


def main():
    game = cameras.game
    geometry = game.read(BED / "geometry.json")
    assert geometry["chosen"] == "B"
    assert geometry["blendSha256"] == game.digest(BED / "K01-Bunk-TurnedBack-B.blend")
    parts = {name: data["triangles"] for name, data in geometry["assets"].items()}
    bundle = BED / "review-bundle"
    assert all(game.digest(bundle / name) == sha for name, sha in game.read(bundle / "files.json").items())

    cameras.OUT, cameras.POSES, cameras.FRONTS = OUTPUT, POSES, ()
    cameras.PRESERVE = tuple(int(part.removeprefix("part_")) for part in parts)
    binary = cameras.observer()
    folder = OUTPUT / "shipping/1080"
    names = [name + ".png" for name, _, _ in POSES]
    if not (folder / "captures.json").is_file():
        cameras.exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725", binary=binary, folder=folder, height=1080,
                     bundle_dir=bundle, seed=cameras.SEED, base_version=755,
                     fixed_step=True, expected_images=names)

    receipt = game.read(folder / "captures.json")
    assert receipt["testOnly"] and receipt["clientSha256"] == game.digest(binary)
    assert [sample["file"] for sample in receipt["samples"]] == names
    for sample in receipt["samples"]:
        assert not sample["seated"] and sample["lockerParts"] == parts
        assert all(sample["visible"].get(part) for part in parts)
        assert receipt["images"][sample["file"]] == game.digest(folder / sample["file"])
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    print(folder, receipt["images"], flush=True)


if __name__ == "__main__":
    main()
