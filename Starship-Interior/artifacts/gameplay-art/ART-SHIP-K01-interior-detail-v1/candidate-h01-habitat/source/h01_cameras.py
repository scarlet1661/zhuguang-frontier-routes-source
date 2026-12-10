"""Write cameras.json of the H01 package: the 12 hab- frames of the survey plus four added close views.

python -B h01_cameras.py      (reads Starship-Unreal-Lab/Automation/Evidence/ShipInteriorSurvey1209/cameras.json)
"""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
SURVEY = LAB / "Automation/Evidence/ShipInteriorSurvey1209/cameras.json"
THROUGH_FLIGHT_DOOR = ("hab-fwd-look-aft", "hab-aft-look-fwd", "hab-420-port", "hab-420-starboard")
ADDED = {
    "h01-door-close": dict(eye=[0, 150, 150], aim=[0, 327, 125], fov=70,
                           why="the airlock inner door square on, from the middle of the door approach"),
    "h01-aft-deck": dict(eye=[-20, 0, 165], aim=[-135, 0, 0], fov=75,
                         why="the tread inside the hold door and the deck fasteners, looking down and aft"),
    "h01-fwd-deck": dict(eye=[270, 0, 165], aim=[373, 0, 0], fov=75,
                         why="the tread inside the flight-deck door and the fasteners of the forward deck tiles"),
    "h01-table-lamp": dict(eye=[120, 120, 150], aim=[196, 276, 235], fov=70,
                           why="the reading lamp above the table and the starboard ceiling liner"),
}


def main():
    survey = json.loads(SURVEY.read_text(encoding="utf-8-sig"))
    frames = {}
    for name, row in survey["frames"].items():
        if not name.startswith("hab-"):
            continue
        frames[name] = dict(eye=row["eye"], aim=row["aim"], fov=row["fov"],
                            openDoors=["n01101", "n01107"] if name in THROUGH_FLIGHT_DOOR else [],
                            source="Starship-Unreal-Lab/Automation/Evidence/ShipInteriorSurvey1209/cameras.json")
    if len(frames) != 12 or any(not n.startswith("hab-") for n in frames):
        raise ValueError(("Expected the 12 hab- frames", sorted(frames)))
    for name, row in ADDED.items():
        frames[name] = dict(eye=row["eye"], aim=row["aim"], fov=row["fov"], openDoors=[], source="added by the author", why=row["why"])
    doc = dict(
        units="ship centimetres, +X toward the nose, +Y starboard, Z up; fov is the horizontal field of view in degrees, 16:9",
        openDoors="leaves shown open in that frame (flight-deck door, as in the survey photographs looking through it); "
                  "the airlock inner door is closed in every frame",
        note="eye / aim / fov of the hab- frames are copied from the survey; these are author CPU previews (Cycles), "
             "the client's exposure and lamps are not reproduced",
        frames=frames)
    (HERE.parent / "cameras.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("CAMERAS", len(frames))


main()
