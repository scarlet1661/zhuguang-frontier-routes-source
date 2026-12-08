"""The two boarding-ramp meshes and the selected mechanical override in isolation."""
import copy
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from TL26Survey.batch03.scope import ART,LAB,ORIGINAL,read,write,sha

B3=LAB/"Automation/Evidence/TL26Batch03"
OLD_SCOPE=LAB/"Automation/Evidence/TL26Batch04Scope"
OUT=LAB/"Automation/Evidence/TL26Batch04Ramp"
HOST=LAB/"Automation/Work/TL26Batch04RampHost"
PRIVATE="/Game/Wayfarer/InspectionTL26Batch04Ramp"
G1="candidate-b4-g1-boarding-ramp"
G1A="candidate-b4-g1a-ramp-touchdown"
UP="SM_TL26_BoardingRamp"
LOW=UP+"Lower"


def prepare():
    baseline=read(B3/"selection.json")
    before=baseline["after"]
    after=copy.deepcopy(before)
    receipts={}
    for pack,expected in ((G1,"9ec3fb1ad47937136f7dd375c7fcd91956a842a34f6f737c3a16ea0ecfe3b0d1"),
                          (G1A,"61c80acf61c0ea8e5c0e302516c4b135c98bafa510b709a9acc02ffc53e8baf7")):
        folder=ART/pack
        manifest=folder/"SHA256SUMS.txt"
        assert sha(manifest)==expected
        sums={}
        for line in manifest.read_text(encoding="utf-8-sig").splitlines():
            h,n=line.split(maxsplit=1)
            path=Path(n.lstrip("*"))
            assert not path.is_absolute() and ".." not in path.parts and path not in sums
            assert sha(folder/path)==h,path
            sums[path]=h
        assert set(sums)=={p.relative_to(folder) for p in folder.rglob("*") if p.is_file() and p!=manifest}
        handoff=ART/("handoff-"+pack.removeprefix("candidate-")+".json")
        assert read(handoff)["deliver"]["sha256sums"]==expected
        receipts[pack]=dict(manifest=expected,files=len(sums),handoff=sha(handoff))
    repl=read(ART/G1/"data/replacement.json")
    assert not repl["add"] and {r["part"] for r in repl["replace"]}=={UP,LOW}
    for r in repl["replace"]:
        k=r["part"];f=r["candidate"]
        assert before[k]["sha256"]==r["base"]["sha256"] and before[k]["triangles"]==r["base"]["triangles"]
        assert sha(ART/G1/f["file"])==f["sha256"]
        after[k]=dict(before[k],pack=G1,file=G1+"/"+f["file"],asset=PRIVATE+"/Meshes/"+k,
                      sha256=f["sha256"],triangles=f["triangles"])
    assert not list((ART/G1A).rglob("*.fbx"))
    assert sum(x["triangles"] for x in after.values())==25617
    selection=dict(before=before,after=after,imports=[after[UP],after[LOW]],
                   baselineSelectionSHA256=sha(B3/"selection.json"),collisionSHA256=baseline["collisionSHA256"])
    write(OUT/"selection.json",selection)
    write(OUT/"package-receipt.json",receipts)
    source=read(ART/"staging-p0/data/mechanisms.json")
    mech=next(m for m in source["mechanisms"] if m["id"]=="boarding_ramp")
    edits=read(ART/G1A/"data/mechanism-proposal.json")["change"]
    assert [r["field"] for r in edits]==["extendCm","partTransforms."+LOW+".t1"]
    assert mech["extendCm"]==edits[0]["from"]==102.3 and edits[0]["to"]==107.5
    assert mech["partTransforms"][LOW]["t1"]==edits[1]["from"]
    mech["extendCm"]=edits[0]["to"]
    mech["partTransforms"][LOW]["t1"]=edits[1]["to"]
    write(OUT/"after/mechanisms.json",source)
    print("B4 ramp",receipts,"parts",len(after),"travel",mech["extendCm"],flush=True)


if __name__=="__main__":
    prepare()
