from pathlib import Path
import os

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / "Automation/Evidence/K01FacetedShell828"
FIT = os.environ.get("WF_K01_SHELL828_STERN_FIT") == "1"
OUT = ROOT/"stern-fit" if FIT else ROOT
NAMES = {
    "part_02467": "/Game/Wayfarer/Meshes/batch_013_part_02467",
    "part_02484": "/Game/Wayfarer/Inspection577/K01Stern/Meshes/part_02484",
    "part_02487": "/Game/Exterior408/Meshes/batch_013_part_02487",
    "part_02488": "/Game/Exterior412/Meshes/batch_013_part_02488",
}
GROUPS = {"roof": ["part_02467"], "stern": ["part_02484"], "shoulders": ["part_02487", "part_02488"]}
if FIT:
    NAMES = {"part_02484":NAMES["part_02484"]}
    GROUPS = {"stern-r1":["part_02484"]}
