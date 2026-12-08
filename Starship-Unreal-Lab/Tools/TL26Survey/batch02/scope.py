"""Private BATCH-02 asset choices. The frozen compound and its project are read-only."""
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1"
OUT = LAB / "Automation/Evidence/TL26Batch02"
P0 = LAB / "Automation/Evidence/TL26SurveyP0"
P0_HOST = LAB / "Automation/Work/TL26SurveyHost"
HOST = LAB / "Automation/Work/TL26Batch02Host"
ORIGINAL = "/Game/Wayfarer/InspectionTL26"
PRIVATE = "/Game/Wayfarer/InspectionTL26Batch02"
STOCK = "staging-p0"
LAB_INSTRUMENTS = "candidate-p1-lab-instruments"
GROUPS = ("candidate-b2-g1-sample-path","candidate-b2-g2-crew-stations","candidate-b2-g3-exterior-works")
MANIFESTS = dict(zip((STOCK,LAB_INSTRUMENTS,*GROUPS),(
    "36c185a0e73bef8a7381ddf29097ed4b2d77af5ba04e40877242017044f35034",
    "bf3cf2ca9e7aa1fdc9ce8d78e30a19375764d4cb52b98fbf827baf483a4e00d8",
    "6a41ca483d91b8c7d1e2693163643deddbee7c7df18a316908e84045ec377326",
    "83644cabe12b7e30a33af70d277d188ad0994f8be56193249fed830103e111a6",
    "6dd46bda9f141902f1f26e8c6768446aa75f3e93fdb7ab96cb7eb24c5a452367")))
def read(p):
    return json.loads(Path(p).read_bytes())
def data(pack, name):
    return read(ART/pack/"data"/(name+".json"))
def sha(p):
    with Path(p).open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()
def write(path, document):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(document,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
def assetrow(part,pack,count,slot,folder):
    file=ART/pack/"fbx"/(part+".fbx")
    return dict(part=part,pack=pack,file=file.relative_to(ART).as_posix(),sha256=sha(file),triangles=int(count),
                slot=slot,asset=folder+"/"+part)
def prepare():
    evidence=read(OUT/"package-receipt.json")
    for pack,h in MANIFESTS.items():
        p=ART/pack
        assert sha(p/"SHA256SUMS.txt")==h,pack
        if pack in GROUPS:
            rows=evidence[pack]
            assert rows["manifest"]==h and set(rows["files"])=={f.relative_to(p).as_posix() for f in p.rglob("*") if f.is_file() and f.name!="SHA256SUMS.txt"}
    spec=data(STOCK,"assembly")["parts"]
    original={name:assetrow(name,STOCK,r["triangles"],r["slot"],ORIGINAL+"/Meshes") for name,r in spec.items()}
    first=data(GROUPS[0],"replacement")["replace"]
    lab_part=next(row for row in first if row["base"]["file"].startswith(LAB_INSTRUMENTS+"/"))
    name=lab_part["part"]
    before=original.copy()
    before[name]=assetrow(name,LAB_INSTRUMENTS,lab_part["base"]["triangles"],spec[name]["slot"],PRIVATE+"/LabP1/Meshes")
    assert before[name]["sha256"]==lab_part["base"]["sha256"]
    after=before.copy()
    count=0
    for pack in GROUPS:
        rows=data(pack,"replacement")["replace"]
        assert len(rows)==len(set(r["part"] for r in rows))==len(list((ART/pack/"fbx").glob("*.fbx")))
        for r in rows:
            k=r["part"]; prev=after[k]; b=r["base"]; c=r["candidate"]
            assert b["file"]==prev["file"] and b["sha256"]==prev["sha256"] and b["triangles"]==prev["triangles"],(k,b,prev)
            out=assetrow(k,pack,c["triangles"],spec[k]["slot"],PRIVATE+"/Final/Meshes")
            assert out["file"]==pack+"/"+c["file"] and out["sha256"]==c["sha256"]
            after[k]=out;count+=1
    changed=[r for r in after.values() if r["pack"] in GROUPS]
    assert len(changed)==15 and count==17 and len(after)==31
    assert after["SM_TL26_Interior_Sample"]["pack"]==GROUPS[1] and after["SM_TL26_Hull_Sample"]["pack"]==GROUPS[2]
    assert sum(v["triangles"] for v in after.values())==17563
    write(OUT/"selection.json",dict(before=before,after=after,imports=[before[name],*changed],
          sourceManifests=MANIFESTS,mechanismsSHA256=sha(ART/STOCK/"data/mechanisms.json"),
          collisionSHA256=sha(ART/GROUPS[2]/"data/collision-proposal.json")))
if __name__=="__main__":
    prepare()

