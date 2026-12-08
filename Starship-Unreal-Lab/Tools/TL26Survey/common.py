"""Private TL-26 inspection. Source packages and the interactive project are read-only."""
import hashlib
import json
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
WORK=LAB/"Automation/Work/TL26SurveyHost"
OUT=LAB/"Automation/Evidence/TL26SurveyP0"
PACKAGE=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/staging-p0"
ROOT="/Game/Wayfarer/InspectionTL26"
EXPECTED="36c185a0e73bef8a7381ddf29097ed4b2d77af5ba04e40877242017044f35034"

def read(path):return json.loads(path.read_bytes())
def data(name):return read(PACKAGE/"data"/(name+".json"))
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf8")
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def check_inputs():
    manifest=PACKAGE/"SHA256SUMS.txt"
    assert sha(manifest)==EXPECTED
    rows={name:h for h,name in (line.split(None,1) for line in manifest.read_text("utf-8-sig").splitlines() if line.strip())}
    assert set(rows)=={f.relative_to(PACKAGE).as_posix() for f in PACKAGE.rglob("*") if f.is_file() and f!=manifest}
    for name,digest in rows.items():assert sha(PACKAGE/name)==digest,name
    handover=read(PACKAGE.parent/"handoff-staging-p0.json")
    assert handover["deliver"]["sha256sums"]==EXPECTED and handover["deliver"]["files"]==len(rows)+1
    assert not any(handover["flags"].values())
    write(OUT/"inputs.json",dict(manifest=EXPECTED,declaredCommit="17b844aa",verifiedEntries=len(rows),
          totalFilesIncludingManifest=len(rows)+1,handoverSHA256=sha(PACKAGE.parent/"handoff-staging-p0.json")))
