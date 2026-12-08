"""Commandlet scope for the single private G1b asset."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from TL26Survey.batch03.scope import ORIGINAL, ART, LAB, read, write, sha
OUT=LAB/"Automation/Evidence/TL26Batch04RampG1b"
HOST=LAB/"Automation/Work/TL26Batch04RampG1bHost"
PRIVATE="/Game/Wayfarer/InspectionTL26Batch04RampG1b"

