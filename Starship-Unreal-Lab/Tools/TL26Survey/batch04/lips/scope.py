"""Shared isolated commandlet for either of the independently mounted cover lips."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from TL26Survey.batch03.scope import ART, LAB, ORIGINAL, read, sha, write

name = os.environ["WF_TL26_COVER_LIP"]
assert name in ("Sill", "Head")
OUT = LAB / "Automation/Evidence/TL26Batch04RampLips" / name.lower()
HOST = LAB / "Automation/Work" / ("TL26Ramp" + name + "LipHost")
PRIVATE = "/Game/Wayfarer/InspectionTL26Ramp" + name + "Lip"
