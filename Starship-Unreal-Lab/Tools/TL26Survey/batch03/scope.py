"""Verify the three frozen deliveries, then resolve only the final private imports."""
import hashlib
import json
import subprocess
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1"
OUT = LAB / "Automation/Evidence/TL26Batch03"
B2 = LAB / "Automation/Evidence/TL26Batch02"
P0 = LAB / "Automation/Evidence/TL26SurveyP0"
P0_HOST = LAB / "Automation/Work/TL26SurveyHost"
HOST = LAB / "Automation/Work/TL26Batch03Host"
ORIGINAL = "/Game/Wayfarer/InspectionTL26"
PRIVATE = "/Game/Wayfarer/InspectionTL26Batch03"
GROUPS = (
    ("candidate-b3-g1-core-and-cradle", "fca17c1ed565676162f579a0330aaf997a8de3cb9fa9798cc63e17da09d6d186", "02469238"),
    ("candidate-b3-g3-read-and-archive", "591d7cd004bde8a96d1de272da928a99bf3360100245f54dd1a6563edc64db3b", "524c7ea2"),
    ("candidate-b3-g2-glovebox-a", "7f7d08556b1d409f018d56473e0f05b5a1b5791368eba01f0a8d0a4d1008217e", "36e65665"),
)
G1,G3,G2 = [row[0] for row in GROUPS]

def read(path):
    return json.loads(Path(path).read_bytes())

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf8")

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def data(pack, key):
    return read(ART/pack/"data"/(key+".json"))

def prepare():
    before=read(B2/"selection.json")["after"]
    after=dict(before)
    receipts={}
    for pack,digest,commit in GROUPS:
        directory=ART/pack
        manifest=directory/"SHA256SUMS.txt"
        assert sha(manifest)==digest, pack
        files={}
        for line in manifest.read_text(encoding="utf-8-sig").splitlines():
            h,name=line.split(maxsplit=1)
            name=name.lstrip("*").removeprefix("./").replace("\\","/")
            assert name not in files and not Path(name).is_absolute() and ".." not in Path(name).parts
            assert sha(directory/name)==h,(pack,name)
            files[name]=h
        assert set(files)=={p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file() and p!=manifest}
        resolved=subprocess.check_output(["git","-C",str(ART),"rev-parse","--verify",commit+"^{commit}"],text=True).strip()
        handoff=ART/("handoff-"+pack.removeprefix("candidate-")+".json")
        receipts[pack]=dict(manifest=digest,commit=resolved,files=files,handoff=sha(handoff))
        spec=data(pack,"replacement")
        for mode in ("replace","add"):
            for row in spec[mode]:
                k=row["part"]; c=row["candidate"]
                if mode=="replace":
                    base=row["base"]; last=after[k]
                    assert (last["sha256"],last["triangles"])==(base["sha256"],base["triangles"]),(k,base,last)
                    slot=last["slot"]
                else:
                    assert k not in after
                    slot=row["slot"]
                    assert slot=="MI_TL26_Surface",(k,slot)
                assert files[c["file"]]==c["sha256"]
                after[k]=dict(part=k,pack=pack,file=pack+"/"+c["file"],sha256=c["sha256"],triangles=c["triangles"],
                              slot=slot,asset=PRIVATE+"/Meshes/"+k)
    imports=[r for k,r in after.items() if r!=before.get(k)]
    assert len(before)==31 and len(after)==47 and len(imports)==19
    assert [after["SM_TL26_"+name]["pack"] for name in ("Interior_Sample","Glass","Probe_Head")]==[G2,G2,G1]
    assert sum(r["triangles"] for r in after.values())==24799
    write(OUT/"package-receipt.json",receipts)
    write(OUT/"selection.json",dict(before=before,after=after,imports=imports,
          baselineSelectionSHA256=sha(B2/"selection.json"),collisionSHA256=sha(ART/G2/"data/collision-proposal.json")))
    print("Final parts",len(after),"private imports",len(imports),"verified files",[len(r["files"]) for r in receipts.values()],flush=True)

if __name__=="__main__":
    prepare()
