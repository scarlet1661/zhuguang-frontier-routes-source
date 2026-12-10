"""Write cameras.json of the C01 package: the 5 hold- frames of the survey plus the author's added views.

python -B c01_cameras.py      (reads Starship-Unreal-Lab/Automation/Evidence/ShipInteriorSurvey1209/cameras.json)

load = "empty": the hold without cargo (before: the base; after: base + fixed parts).
load = "drawn": the drawn load state (before: base + cargo stand-ins; after: the same + every new part).
"""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
SURVEY = LAB / "Automation/Evidence/ShipInteriorSurvey1209/cameras.json"
ADDED = {
    "c01-aft-bulkhead": dict(eye=[-450, 0, 150], aim=[-721, 0, 145], fov=90,
                             why="the service door wall: closing plate, architraves, handles, guards, extinguisher, strap rack, first aid, net roll"),
    "c01-aft-bulkhead-port": dict(eye=[-620, -100, 140], aim=[-721, -180, 130], fov=65, why="close view of the fittings port of the service door"),
    "c01-aft-bulkhead-starboard": dict(eye=[-620, 100, 140], aim=[-721, 185, 140], fov=65, why="close view of the fittings starboard of the service door"),
    "c01-forward-bulkhead": dict(eye=[-480, 0, 150], aim=[-209, 0, 145], fov=90,
                                 why="the habitat door wall: architraves, handles, guards, locker, control plate, extinguisher, strap rack"),
    "c01-forward-bulkhead-port": dict(eye=[-300, -130, 140], aim=[-209, -180, 135], fov=65, why="close view of the locker and placard frame"),
    "c01-forward-bulkhead-starboard": dict(eye=[-300, 120, 140], aim=[-209, 175, 135], fov=65, why="close view of the control plate, extinguisher and strap rack"),
    "c01-port-wall-fwd": dict(eye=[-350, -100, 150], aim=[-330, -309, 115], fov=75,
                              why="port forward bay: fastener rows, rub rail, lashing track and rings, return grille, rib"),
    "c01-starboard-wall-fwd": dict(eye=[-350, 100, 150], aim=[-330, 309, 115], fov=75, why="starboard forward bay, the same set"),
    "c01-port-wall-aft": dict(eye=[-630, -100, 150], aim=[-630, -309, 115], fov=75, why="port aft bay and the riser at X -680"),
    "c01-rib-port": dict(eye=[-520, -90, 140], aim=[-563, -309, 105], fov=60, why="the frame rib between two bays with its vertical track and rings"),
    "c01-cold-chain": dict(eye=[-470, -150, 125], aim=[-478, -300, 95], fov=75,
                           why="the cold-chain unit: floor frame, refrigerant lines to the kick plate gland, door handle and hinges"),
    "c01-deck-slot": dict(eye=[-450, -60, 165], aim=[-385, -215, 20], fov=75,
                          why="slot 0 empty: plinth eyes, rail rings, entry wear plate, guide rail end stops, scuff strips"),
    "c01-rail-ends": dict(eye=[-630, 95, 120], aim=[-705, 225, 15], fov=70, why="the aft ends of the starboard tie-down rails and the bulkhead kick plates"),
    "c01-terminal": dict(eye=[-345, -30, 115], aim=[-305, -112, 4], fov=60, why="the cargo terminal foot: anchor bolts and the feed cable protector"),
    "c01-ceiling-fwd": dict(eye=[-480, 0, 150], aim=[-330, 0, 320], fov=85, why="the forward half of the ceiling (the survey frame looks aft)"),
    "c01-ceiling-beam": dict(eye=[-330, -60, 140], aim=[-410, 130, 290], fov=75, why="the centre beam with its stubs, pad-eyes, diffuser and the raceway between the trays"),
    "c01-cove-port": dict(eye=[-400, -40, 150], aim=[-225, -290, 245], fov=65, why="the port cove pipes carried into the forward bulkhead, and the riser clips"),
    "c01-loaded-look-aft": dict(eye=[-250, 0, 165], aim=[-900, 0, 130], fov=80, load="drawn", why="the survey entry view with the drawn load state"),
    "c01-loaded-slot0": dict(eye=[-380, -35, 165], aim=[-380, -222, 85], fov=80, load="drawn", why="slot 0 with 8 crates: two high lashings, edge protectors, pallet locks"),
    "c01-loaded-slot1": dict(eye=[-380, 35, 165], aim=[-380, 222, 85], fov=80, load="drawn", why="slot 1 with 6 crates: one high and one low lashing"),
    "c01-loaded-slot3": dict(eye=[-600, -30, 150], aim=[-580, -222, 70], fov=80, load="drawn", why="slot 3 with 4 crates in the fore row: one lashing, the aft row empty"),
    "c01-loaded-hook": dict(eye=[-290, -105, 75], aim=[-334, -150, 40], fov=60, load="drawn", why="close view: hook in the plinth eye, ratchet, pallet side lock on the guide rail"),
}


def main():
    survey = json.loads(SURVEY.read_text(encoding="utf-8-sig"))
    frames = {}
    for name, row in survey["frames"].items():
        if name.startswith("hold-"):
            frames[name] = dict(eye=row["eye"], aim=row["aim"], fov=row["fov"], load="empty", openDoors=[],
                                source="Starship-Unreal-Lab/Automation/Evidence/ShipInteriorSurvey1209/cameras.json")
    if len(frames) != 5:
        raise ValueError(("Expected the 5 hold- frames", sorted(frames)))
    for name, row in ADDED.items():
        frames[name] = dict(eye=row["eye"], aim=row["aim"], fov=row["fov"], load=row.get("load", "empty"), openDoors=[],
                            source="added by the author", why=row["why"])
    doc = dict(
        units="ship centimetres, +X toward the nose, +Y starboard, Z up; fov is the horizontal field of view in degrees, 16:9",
        load="empty: no cargo (before = base, after = base + fixed parts). drawn: slot 0 holds 8 small crates, slot 1 six, slot 3 four "
             "(before = base + the author's cargo stand-ins, after = the same + fixed and crate-borne parts)",
        note="eye / aim / fov of the hold- frames are copied from the survey; these are author CPU previews (Cycles). The client's exposure "
             "and lamps are not reproduced; crates and pallets are the author's stand-in boxes, not the client's cargo meshes; the runtime "
             "signs and widgets of the hold are not drawn.",
        frames=frames)
    (HERE.parent / "cameras.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("CAMERAS", len(frames), "drawn", sum(1 for f in frames.values() if f["load"] == "drawn"))


main()
