"""Capture the selected flush galley doors in the two existing Shipping observers."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from GalleySinkA.client import BASE as DRINK, SEED, combined_bundle, game, stage_meshes
from GalleyCounterDoors.flush_review import photograph

ROOT = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
OUT = ROOT / "inset-a"
BEFORE = ROOT / "front-c-louvers/lip-finish"


def main():
    if sys.argv[1:] not in ([], ["--narrow"]):
        raise SystemExit("Usage: inset_a_client.py [--narrow]")
    narrow = bool(sys.argv[1:])
    if narrow:
        output, before = OUT / "narrow-reveal", OUT
        model = "K01-Galley-Inset-A-Narrow.blend"
        cook, container = "K01GalleyRevealCook", "zzzzzzzzzzzzzzzzzzzzzzzzK01GalleyReveal_772_P"
        required = ("part_00169", "part_00171")
    else:
        output, before = OUT, BEFORE
        model = "K01-Galley-Inset-A.blend"
        cook, container = "K01GalleyInsetACook", "zzzzzzzzzzzzzzzzzzzzzzzK01GalleyInsetA_771_P"
        required = ("part_00169", "part_00171", "part_01336", "part_01337", "part_01338", "part_01339")
    shape = game.read(output / "geometry.json")
    assert shape["blendSha256"] == game.digest(output / model)
    counts = {key: asset["triangles"] for key, asset in shape["assets"].items()}
    assert set(counts)==set(required) if narrow else len(counts)==25
    stage_meshes(output, cook, container)
    native = game.read(output / "native-reopen.json")
    assert native == game.read(output / "native-import.json")
    assert counts == {key: sum(mesh["lods"][0]["counts"]) for key, mesh in native.items()}
    packet = combined_bundle(output, before)
    photos = {}
    for height, observer, image in (
        (720, DRINK / "observer", "galley.png"),
        (1080, ROOT / "closed-detail/detail-camera/observer", "doors-oblique.png"),
    ):
        original = before / "shipping" / str(height)
        photos[str(height)] = photograph(
            height, observer, original, packet, counts, output=output, required_at_1080=required,
        )
        old = game.read(original / "captures.json")["images"][image]
        new = game.digest(output / "shipping" / str(height) / image)
        assert old != new and new == photos[str(height)]["afterImages"][image]
        print("Shipping", height, image, new, flush=True)
    game.write(output / "photo-review.json", {
        "testOnly": True, "desktopInstalled": False, "seedSha256": game.digest(SEED),
        "modelSha256": shape["blendSha256"],
        "original": str(before.relative_to(LAB)), "photos": photos,
    })


if __name__ == "__main__":
    main()
