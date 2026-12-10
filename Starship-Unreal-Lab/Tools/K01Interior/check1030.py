"""Verify the mounted inspection and track the game-side motion independently of author reports."""
from pathlib import Path
import json, hashlib
ROOT = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01Interior1030"
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.file_digest(p.open("rb"),"sha256").hexdigest()
def run():
    result={}
    for take, count in (("fit2",32),("doors2",5),("walk",323)):
        root=ROOT/(take+"-M02R2-H03R2-C02")/"haven/1080"
        a=read(root/"phase-108.json")
        c=read(root/"player-camera.json")
        m=read(root/"mounted.json")
        assert a["passed"] and a["actualPackagedClient"] and not any(a[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
        assert digest(root/"phase-108.json")==c["rawSHA256"]
        assert m["before"]==m["after"] and m["observed"]==m["requested"]=={"H03R2":15,"M02R2":15,"C02":26}
        r=a["presentationMetrics"]
        assert r["modules"]==58 and not r["missing"] and read(root/"verified.json")["passed"]
        shots=r["samples"]
        assert len(shots)==len(c["screenshots"])==count
        assert c["clientSHA256"]==read(ROOT/"client/build.json")["sha256"]
        result[take]=dict(images=count,client=c["clientSHA256"],phase=c["rawSHA256"],modules=m["observed"])
        if take=="doors2":
            for s,dist in zip(shots,[45,92.5,140,92.5,45]):
                binds=s["leafBindings"]
                assert [x["node"] for x in binds]==["n01115","n01127"]
                for j,q in enumerate(binds):
                    assert abs(q["leafY"]-(2*j-1)*dist)<.001 and q["relative"]==shots[0]["leafBindings"][j]["relative"]
            result[take]["centres"]=[[round(b["leafY"],2) for b in s["leafBindings"]] for s in shots]
        elif take=="fit2":
            groups=[q['cargoVisibleGroups'] for q in shots[-6:]]
            assert groups==[0,0,8,8,0,0]
            result[take]["groups"]=groups
        else:
            checks=[q for q in r["contacts"] if "view" in q]
            assert [q["view"] for q in checks]==[s["view"] for s in shots[1:]] and not any(q["blocked"] for q in checks)
            result[take]["capsuleSegments"]=len(checks)
    for k in ("C02","H03R2"):
        assert not read(ROOT/k/"contacts.json")
        assert not read(ROOT/k/"selection.json")["openSections"]
    (ROOT/"acceptance.json").write_text(json.dumps(result,indent=2))
    print("K01 1030: fixture poses, packaging and camera sweeps passed")
if __name__=="__main__":run()
