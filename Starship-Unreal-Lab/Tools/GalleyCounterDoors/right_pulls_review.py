"""Import, reopen and photograph the galley's four private replacement meshes."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import BASE as DRINK, combined_bundle, game, stage_meshes
from GalleyCounterDoors.flush_boards import compare, gray
from GalleyCounterDoors.flush_review import photograph

ROOT = LAB/"Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
BASE = ROOT/"front-c-louvers/lip-finish"
OUT = BASE.parent/"right-edge-pulls"


def main():
    design = game.read(OUT/"geometry.json")
    counts = {k:r["triangles"] for k,r in design["assets"].items()}
    leaves = ("part_00169","part_00171")
    pulls = ("part_01334","part_01335")
    assert set(counts)==set(leaves+pulls)
    stage_meshes(OUT,"K01GalleyRightPullCook","zzzzzzzzzzzzzzzzzzzzzzK01GalleyRightPull_770_P")
    native = game.read(OUT/"native-reopen.json")
    assert native==game.read(OUT/"native-import.json")
    for key,data in native.items():
        assert sum(data["lods"][0]["counts"])==counts[key]
        assert len(data["lods"])==1, (key,"check lower LOD handle position")
    packet = combined_bundle(OUT,BASE)
    photos = {}
    for height,observer in ((720,DRINK/"observer"),(1080,ROOT/"closed-detail/detail-camera/observer")):
        photos[str(height)] = photograph(height,observer,BASE/"shipping"/str(height),packet,counts,
                                         output=OUT,required_at_1080=leaves)
    for height,name,rect,plate in ((720,"galley.png",(339,422,942,716),"aisle-pair.png"),
                                  (1080,"doors-oblique.png",(247,331,1575,1036),"doors-pair.png")):
        pair=photos[str(height)]
        assert pair["beforeImages"][name]!=pair["afterImages"][name]
        rel=Path("shipping")/str(height)/name
        compare(plate,BASE/rel,OUT/rel,rect,output=OUT,labels=("改前 · 上方压柄","改后 · 右侧桥形把手"))
    gray(OUT,(("installation","两扇门 · 右侧自由边"),("grip-on-door","斜侧 · 握持空间"),
              ("grip-back","把手背面 · 两只安装脚")))
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,photos=photos,
               nativeMeshes=len(native),source=game.digest(OUT/"geometry.json"),
               underlay=str(BASE.relative_to(LAB)),measurements=design["measurements"],
               modelViews=game.digest(OUT/"model-views.png")))
    print("matched Shipping views",list(photos),flush=True)


if __name__=="__main__":
    main()
