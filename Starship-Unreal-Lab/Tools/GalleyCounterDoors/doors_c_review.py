"""Accept the selected vented and wet cabinet fronts against the same continuous worktop."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/"Tools"))
from GalleySinkA.client import BASE as DRINK, combined_bundle, game, stage_meshes
from GalleyCounterDoors.flush_review import photograph
from GalleyCounterDoors.flush_boards import compare, gray

ROOT = LAB/"Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
BASE = ROOT/"unified-worktop"
OUT = ROOT/"front-c-louvers"
LIP_FINISH = "--lip-finish" in sys.argv
UNDERLAY = OUT if LIP_FINISH else BASE
if LIP_FINISH: OUT = OUT/"lip-finish"


def main():
    design = game.read(OUT/"geometry.json")
    if LIP_FINISH:
        stage_meshes(OUT,"K01GalleyLouverHemCook","zzzzzzzzzzzzzzzzzzzzzK01GalleyLouverHem_769_P")
    else:
        stage_meshes(OUT,"K01GalleyFrontCCook","zzzzzzzzzzzzzzzzzzzzK01GalleyFrontC_768_P")
    imported = game.read(OUT/"native-import.json")
    assert imported == game.read(OUT/"native-reopen.json")
    counts = {k:r["triangles"] for k,r in design["assets"].items()}
    assert set(imported) == set(counts)
    for k, expected in counts.items():
        assert sum(imported[k]["lods"][0]["counts"]) == expected, k
    bundle = combined_bundle(OUT, UNDERLAY)
    if LIP_FINISH:
        counts = {**{k:r["triangles"] for k,r in game.read(UNDERLAY/"geometry.json")["assets"].items()},**counts}
    photos = {}
    for height, camera in ((720,DRINK/"observer"),(1080,ROOT/"closed-detail/detail-camera/observer")):
        photos[str(height)] = photograph(height,camera,BASE/"shipping"/str(height),bundle,counts,output=OUT,
                                         required_at_1080=("part_00169","part_00171",*[f"part_{n:05d}" for n in range(1336,1340)]))
    for height,img,box,name in ((720,"galley.png",(339,422,942,716),"aisle-pair"),
                                (1080,"doors-oblique.png",(247,331,1575,1036),"doors-pair")):
        pair = photos[str(height)]
        assert pair["beforeImages"][img] != pair["afterImages"][img]
        rel = Path("shipping")/str(height)/img
        compare(name+".png", BASE/rel, OUT/rel, box, output=OUT, labels=("改前 · 一体台面","C · 百叶与水槽柜"))
    gray(OUT,(("front-assembly","下柜总成 · 共用柜框"),("louver-underside","左门 · 从下方看风口"),
              ("sink-press","右门 · 浅压折边")))
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,photos=photos,
               sourceGeometry=game.digest(OUT/"geometry.json"),underlay=str(UNDERLAY.relative_to(LAB)),
               nativeMeshes=len(imported),
               cabinetDetail=design["formedFronts"],greyModels=game.digest(OUT/"model-views.png")))
    print("Matched Shipping captures",list(photos),flush=True)


if __name__ == "__main__":
    main()
