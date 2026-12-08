"""Two matched player-height views of the closed fronts and the draining wing."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
EV = LAB / "Automation/Evidence/K01GalleySinkStudy"
BASE = EV / "fixed-a/fit-r2"
OUT = EV / "lower-cabinets/closed-detail"
sys.path.insert(0, str(LAB / "Tools/CabinLockers760"))
import observe as cabinet

POSES = (("doors-oblique", (-99, -74, 142), (-65, -199, 74)),
         ("drainboard", (-25, -125, 154), (-36, -238, 106)))


def main():
    game = cabinet.game
    models = game.read(OUT / "geometry.json")["assets"]
    cabinet.OUT = OUT / "detail-camera"
    cabinet.POSES, cabinet.FRONTS = POSES, ()
    cabinet.PRESERVE = tuple(int(part.split("_")[1]) for part in models)
    binary = cabinet.observer()
    names = [name + ".png" for name, _, _ in POSES]
    before_models = game.read(BASE / "geometry.json")["assets"]
    baseline = {k: before_models[k]["triangles"] if k in before_models else v["sourceTriangles"]
                for k, v in models.items()}
    samples = {}
    for state, content, counts in (("before", BASE, baseline),
                                   ("after", OUT, {k: v["triangles"] for k, v in models.items()})):
        folder = OUT / "detail-camera" / state / "1080"
        if not (folder / "captures.json").is_file():
            cabinet.exterior.observe_stop_request()
            game.guard.idle(game.host)
            game.capture("Distribution725", binary=binary, folder=folder, height=1080,
                         bundle_dir=content / "review-bundle", seed=cabinet.SEED,
                         base_version=755, fixed_step=True, expected_images=names)
        receipt = game.read(folder / "captures.json")
        assert receipt["clientSha256"] == game.digest(binary)
        assert set(receipt["images"]) == set(names)
        assert all(game.digest(folder / n) == sha for n, sha in receipt["images"].items())
        safety = game.read(folder / "client-safety.json")
        assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
        for s in receipt["samples"]:
            assert s["lockerParts"] == counts, (state, s["lockerParts"], counts)
            assert all(s["visible"].get(k) for k in counts)
            camera = tuple(s[k] for k in ("cameraLocal", "rotation", "fov", "seated"))
            if state == "before":
                samples[s["file"]] = camera
            else:
                assert camera == samples[s["file"]]
        print(state, receipt["images"], flush=True)


if __name__ == "__main__":
    main()
