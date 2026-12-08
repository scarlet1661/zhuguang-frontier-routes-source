"""Native reopen and matched Shipping photographs of the continuous counter."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import BASE as DRINK, combined_bundle, game, stage_meshes
from GalleyCounterDoors.flush_review import photograph
from GalleyCounterDoors.flush_boards import compare, gray

ROOT = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
PREVIOUS = ROOT/"flush-drainboard"
OUT = ROOT/"unified-worktop"


def native():
    shape = game.read(OUT/"geometry.json")
    stage_meshes(OUT,"K01GalleyUnifiedTopCook","zzzzzzzzzzzzzzzzzzzK01GalleyUnifiedTop_767_P")
    reopened = game.read(OUT/"native-reopen.json")
    assert reopened == game.read(OUT/"native-import.json")
    counts = {k:r["triangles"] for k,r in shape["assets"].items()}
    assert {k:sum(r["lods"][0]["counts"]) for k,r in reopened.items()} == counts
    packet = combined_bundle(OUT,PREVIOUS)
    groups = {}
    observed = set()
    for size,observer in ((720,DRINK/"observer"),(1080,ROOT/"closed-detail/detail-camera/observer")):
        groups[str(size)] = photograph(size,observer,PREVIOUS/"shipping"/str(size),packet,counts,output=OUT)
        receipt = game.read(OUT/"shipping"/str(size)/"captures.json")
        for sample in receipt["samples"]:
            observed.update(counts.keys() & sample["lockerParts"].keys())
    assert observed == set(counts)
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,worktopFit=shape["worktopFit"],
                                          changedTriangles=counts,photos=groups))
    print("Verified",sorted(observed),list(groups),flush=True)


def plates():
    labels=("改前","一体台面")
    for name,h,file,rect in (("aisle-pair",720,"galley.png",(300,246,974,450)),
                             ("counter-pair",1080,"doors-oblique.png",(105,80,1674,338)),
                             ("join-pair",1080,"drainboard.png",(367,359,1094,651))):
        rel=Path("shipping")/str(h)/file
        compare(name+".png",PREVIOUS/rel,OUT/rel,rect,labels=labels,output=OUT)
    gray(OUT,(("assembled","斜前 · 全台装配"),("overhead","俯看 · 两个工作区"),
              ("formed-sheet","台面单件 · 盆体与沥水筋")))


if __name__=="__main__":
    {"native":native,"plates":plates}[sys.argv[1]]()
