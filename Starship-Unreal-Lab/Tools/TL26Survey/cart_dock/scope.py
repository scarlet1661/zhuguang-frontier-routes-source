"""Select the machine room and cart once for the complete docking-cycle inspection."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from TL26Survey.batch03.scope import ART, LAB, ORIGINAL, read, sha, write

BASE = LAB / "Automation/Evidence/TL26HelmSeatB7R1"
OUT = LAB / "Automation/Evidence/TL26CartDockCycle"
HOST = LAB / "Automation/Work/TL26CartDockCycleHost"
PRIVATE = "/Game/Wayfarer/InspectionTL26CartDockCycle"
ROOM_PACKS = ("candidate-machinery-module-b", "candidate-machinery-starboard-b",
              "candidate-machinery-handover-b", "candidate-machinery-cart-return-a")
WHEELS = "candidate-cart-wheel-handoff"
CYCLE = "candidate-cart-dock-full-cycle"


def prepare():
    before = read(BASE / "selection.json")["after"]
    changes = {}
    for pack in ROOM_PACKS:
        data = read(ART / pack / "data/replacement.json")
        for row in data["replace"] + data["add"]:
            name = row["part"]
            candidate = row["candidate"]
            slot = row.get("slot") or (changes.get(name) or before[name])["slot"]
            changes[name] = dict(part=name, pack=pack, file=pack + "/" + candidate["file"],
                                 sha256=candidate["sha256"], triangles=candidate["triangles"],
                                 slot=slot, asset=f"{PRIVATE}/Meshes/{name}")
    proof = read(LAB / "Automation/WorkRelay/orders/ZG-TL26-CART-WHEEL-EXPORT-R1/geometry-check.json")
    wheel_binding = read(ART / WHEELS / "binding.json")
    for row in wheel_binding["replaceInPlace"] + wheel_binding["add"]:
        name = row["asset"]
        if "overwrites" in row:
            assert changes[name]["sha256"] == row["overwrites"]["sha256"], name
        else:
            assert name not in changes and name not in before, name
        wheel = proof["files"][name]
        changes[name] = dict(part=name, pack=WHEELS, file=WHEELS + "/" + row["file"],
                             sha256=wheel["sha256"], triangles=wheel["triangles"],
                             slot="MI_TL26_Surface", asset=f"{PRIVATE}/Meshes/{name}")
    for row in changes.values():
        assert sha(ART / row["file"]) == row["sha256"], row["file"]
    assert changes["SM_TL26_ServiceCart"]["pack"] == ROOM_PACKS[-1]
    assert changes["SM_TL26_Interior_Crew"]["pack"] == ROOM_PACKS[-2]
    collision = ART / ROOM_PACKS[-1] / "data/collision-proposal.json"
    write(OUT / "selection.json", dict(before=before, after=before | changes,
          imports=list(changes.values()), collisionSHA256=sha(collision),
          baselineSelectionSHA256=sha(BASE / "selection.json")))
    print(len(changes), "private imports selected for the complete cycle")


if __name__ == "__main__":
    prepare()
