"""Mount only the drink station over the photographed MAIN760 galley in an isolated Shipping client."""
import os
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / "Automation/Evidence"
STOCK = EVIDENCE / "K01CabinLockers760"
OUT = EVIDENCE / "K01GalleyDrinkStudy/cradles-b"
sys.path.insert(0, str(LAB / "Tools"))
from CargoDeck753.prepare import exterior, game, stage_meshes


def overlay():
    target = OUT / "review-bundle"
    target.mkdir(exist_ok=True)
    files = {}
    for source in (STOCK / "review-bundle", OUT / "bundle"):
        for name, digest in game.read(source / "files.json").items():
            assert Path(name).name == name and name not in files
            assert game.digest(source / name) == digest
            if not (target / name).exists():
                os.link(source / name, target / name)
            assert game.digest(target / name) == digest
            files[name] = digest
    game.write(target / "files.json", files)
    return target


def photograph(height):
    baseline = STOCK / "shipping/after" / str(height)
    expected = game.read(baseline / "captures.json")
    observer = game.read(STOCK / "observer/build.json")
    binary = STOCK / "observer" / observer["binary"]
    assert game.digest(binary) == observer["sha256"] == expected["clientSha256"]
    assert game.digest(baseline / "galley.png") == expected["images"]["galley.png"]
    folder = OUT / "shipping" / str(height)
    seed = EVIDENCE / "Circuit16/normal/shipping/720/crew-seed.json"
    contents = overlay()
    if not (folder / "captures.json").exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725", binary=binary, folder=folder, bundle_dir=contents, height=height,
                     seed=seed, base_version=755, fixed_step=True, expected_images=list(expected["images"]))
    shot = game.read(folder / "captures.json")
    assert shot["clientSha256"] == expected["clientSha256"]
    current_view = next(s for s in shot["samples"] if s["file"]=="galley.png")
    original_view = next(s for s in expected["samples"] if s["file"]=="galley.png")
    for key in ("cameraLocal","rotation","fov","seated"):
        assert current_view[key] == original_view[key],key
    assert game.digest(folder / "galley.png") == shot["images"]["galley.png"] != expected["images"]["galley.png"]
    safety = game.read(folder / "client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    print(height, shot["images"]["galley.png"], flush=True)


if __name__ == "__main__":
    action = sys.argv[1]
    if action in ("stage","review"):
        stage_meshes(OUT, "K01GalleyDrinkBCook", "zzzzzzzzzzzzzK01GalleyDrinkB_761_P")
        if action=="review":
            for height in (720,1080):
                photograph(height)
    elif action == "photo":
        photograph(int(sys.argv[2]))
    else:
        raise ValueError(action)
