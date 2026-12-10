"""Write cameras.json of the H02 package: the 12 hab- frames of the survey plus the author's added views.

python -B h02_cameras.py      (reads Starship-Unreal-Lab/Automation/Evidence/ShipInteriorSurvey1209/cameras.json)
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
    "h02-airlock-door": dict(eye=[0, 150, 150], aim=[0, 327, 125], fov=70,
                             why="the airlock inner door square on, from the middle of the door approach"),
    "h02-aft-bulkhead": dict(eye=[-30, 0, 150], aim=[-191, 0, 118], fov=82,
                             why="the hold door wall: extinguisher, torch, control plate, first aid, breather box, handles, post guards"),
    "h02-aft-bulkhead-port": dict(eye=[-95, -60, 140], aim=[-191, -128, 112], fov=60,
                                  why="close view of the fittings port of the hold door"),
    "h02-aft-bulkhead-starboard": dict(eye=[-95, 70, 140], aim=[-191, 135, 115], fov=60,
                                       why="close view of the fittings starboard of the hold door"),
    "h02-forward-bulkhead": dict(eye=[250, 0, 150], aim=[407, 0, 118], fov=82,
                                 why="the flight deck door wall: handles, control plate, kick plate, locker, hooks, torch"),
    "h02-forward-bulkhead-starboard": dict(eye=[310, 70, 145], aim=[407, 150, 140], fov=60,
                                           why="close view of the locker, hook rail and torch"),
    "h02-ceiling-aft": dict(eye=[-110, 20, 120], aim=[120, -40, 262], fov=85,
                            why="the ceiling from the aft end: liner panels, tray screws, feed conduits, raceway, detectors, nozzles"),
    "h02-ceiling-star-map": dict(eye=[110, -40, 125], aim=[235, -225, 258], fov=82,
                                 why="the framed opening left under the star map, and the port wall trunking beyond it"),
    "h02-port-band": dict(eye=[40, 40, 165], aim=[0, -321, 236], fov=70,
                          why="the service trunking on the strip of port wall between the furniture and the cove"),
    "h02-cove-starboard": dict(eye=[250, -40, 150], aim=[300, 303, 252], fov=75,
                               why="the starboard cove diffusers and the starboard ceiling fittings"),
    "h02-aft-deck": dict(eye=[-20, 0, 165], aim=[-125, 0, 0], fov=75,
                         why="the tread inside the hold door and the deck fasteners"),
    "h02-forward-deck": dict(eye=[270, 0, 165], aim=[373, 0, 0], fov=75,
                             why="the tread inside the flight deck door and the fasteners of the forward deck tiles"),
    "h02-galley-mat": dict(eye=[-60, -20, 165], aim=[-60, -150, 0], fov=75, why="the runner mat in front of the galley"),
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
    if len(frames) != 12:
        raise ValueError(("Expected the 12 hab- frames", sorted(frames)))
    for name, row in ADDED.items():
        frames[name] = dict(eye=row["eye"], aim=row["aim"], fov=row["fov"], openDoors=[], source="added by the author", why=row["why"])
    doc = dict(
        units="ship centimetres, +X toward the nose, +Y starboard, Z up; fov is the horizontal field of view in degrees, 16:9",
        openDoors="leaves shown open in that frame (flight deck door, as in the survey photographs looking through it); "
                  "the airlock inner door is closed in every frame",
        note="eye / aim / fov of the hab- frames are copied from the survey; these are author CPU previews (Cycles). The client's "
             "exposure and lamps are not reproduced, and the furniture shown is the import-manifest furniture, not the later "
             "meshes the client carries (galley, berths, dining wall, lockers).",
        frames=frames)
    (HERE.parent / "cameras.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("CAMERAS", len(frames))


main()
