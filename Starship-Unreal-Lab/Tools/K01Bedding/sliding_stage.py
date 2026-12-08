from pathlib import Path
import argparse
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from GalleySinkA.client import stage_meshes, combined_bundle, game

STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "underbunk-fronts/sliding-e"
BASE = STUDY / "turned-back-b/blanket-relaxed"

def current_stock():
    # Use the native count of the installed cupboard revision only when its asset SHA matches.
    record = LAB / "Automation/Evidence/K01CabinLockers760"
    hashes = game.read(record / "native-ready.json")
    native = game.read(record / "native-reopen.json")
    geometry = game.read(OUT / "geometry.json")
    for part, definition in geometry["assets"].items():
        local = "Content/" + definition["asset"].removeprefix("/Game/") + ".uasset"
        if local in hashes and game.digest(LAB/local) == hashes[local]:
            definition["sourceTriangles"] = sum(native[part]["lods"][0]["counts"])
            definition["sourceSlots"] = [slot[0] for slot in native[part]["materials"]]
    game.write(OUT / "geometry.json", geometry)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stage the under-bunk sample in its private review bundle.")
    parser.parse_args()
    current_stock()
    stage_meshes(OUT, "K01BunkBypassECook", "zzzzzzzzzzzzzzzzzzzK01BunkBypassE_780_P")
    combined_bundle(OUT, BASE)
