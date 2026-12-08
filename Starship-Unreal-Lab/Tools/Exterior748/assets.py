"""The three approved exterior details. Paths are the meshes the ordinary client loads."""
import os
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/Exterior748"
NAMES = {f"part_{i:05d}": f"/Game/Wayfarer/Meshes/batch_013_part_{i:05d}"
         for i in [2467, 2468, 2469, 2470, 2471, 2472, 2492, 2494]}
NAMES["part_02488"] = "/Game/Exterior412/Meshes/batch_013_part_02488"
DOOR = "SM_C03_CargoDoor_Fore"
NAMES[DOOR] = "/Game/Wayfarer/Inspection514/Exterior/Meshes/" + DOOR
FIRST_NAMES=NAMES.copy()
FIT = os.environ.get("WF_EXTERIOR_FACE_FIT")=="1"
if FIT:
    OUT = OUT/"face-fit"
    NAMES = {DOOR:NAMES[DOOR],"part_01901":"/Game/Wayfarer/Meshes/batch_010_part_01901"}

def relative(asset):
    return Path("Content") / (asset.removeprefix("/Game/") + ".uasset")
