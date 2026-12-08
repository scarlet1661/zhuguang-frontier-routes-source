"""Only the revised helm seat is imported into the R1 inspection host."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from TL26Survey.batch03.scope import ART, LAB, ORIGINAL, read, sha, write

BASE = LAB / "Automation/Evidence/TL26HelmSeatB7"
OUT = LAB / "Automation/Evidence/TL26HelmSeatB7R1"
HOST = LAB / "Automation/Work/TL26HelmSeatB7R1Host"
PRIVATE = "/Game/Wayfarer/InspectionTL26HelmSeatB7R1"
PART = "SM_TL26_HelmSeat"
PACK = "candidate-b7-r1-helm-seat-neck-feet"


def prepare():
    b7 = read(BASE / "selection.json")
    handoff = read(ART / "handoff-b7-r1-helm-seat-neck-feet.json")
    row, = read(ART / PACK / "data/replacement.json")["replace"]
    assert sha(ART / PACK / "SHA256SUMS.txt") == handoff["deliver"]["sha256sums"]
    before = b7["after"]
    assert len(before) == 49 and row["part"] == PART
    assert before[PART]["sha256"] == row["base"]["sha256"] == sha(ART / row["base"]["file"])
    candidate = row["candidate"]
    assert candidate["triangles"] == 1778 and sha(ART / PACK / candidate["file"]) == candidate["sha256"]
    new = dict(before[PART], pack=PACK, file=PACK + "/" + candidate["file"],
               asset=PRIVATE + "/Meshes/" + PART, sha256=candidate["sha256"], triangles=1778)
    after = dict(before, **{PART: new})
    write(OUT / "selection.json", dict(before=before, after=after, imports=[new],
          baselineSelectionSHA256=sha(BASE / "selection.json"), collisionSHA256=b7["collisionSHA256"]))
