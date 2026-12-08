"""Compare original ordinary-client frames with the installed desktop and final aft eye."""
import hashlib
import json
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools/K01HelmIntegration/craft"))
from compare_r8 import board,frame

evidence=lab/"Automation/Evidence/K01HelmIntegration"
release=lab/"Automation/Evidence/IntegratedDeparture"


def original(path):
    with path.open("rb") as source:
        sha=hashlib.file_digest(source,"sha256").hexdigest()
    record=json.loads((path.parent/"installation.json").read_bytes())
    if record["views"].get(path.name)!=sha:
        raise ValueError(f"Photograph differs from original client receipt: {path}")
    return frame(path)


def comparison():
    out=evidence/"craft-r12/comparisons"
    out.mkdir(parents=True,exist_ok=True)
    old=json.loads((evidence/"craft-r9/before.json").read_bytes())["pilot-workspace-clean.png"]
    active=json.loads((release/"desktop-installation.json").read_bytes())
    proof=json.loads(Path(active["ordinaryClientSmoke"]).read_bytes())
    if not proof["passed"] or proof["modules"]!=56:
        raise ValueError("Final desktop capture is not ready")
    first=Path(old["path"])
    if hashlib.sha256(first.read_bytes()).hexdigest()!=old["sha256"]:
        raise ValueError("Old desktop frame changed")
    aft=lambda v:original(evidence/v/"panorama/haven/1080/look-forward.png").crop((210,48,1710,1040))
    board(out/"desktop-and-aft.jpg","红隼 · 同机位普通客户端实拍",
          [("驾驶员眼点，四块实时屏",frame(first),original(Path(proof["image"]))),
           ("椅后同一点正向看全舱，同幅裁切",aft("craft-before"),aft("craft-r12"))],860)


if __name__=="__main__":
    comparison()

