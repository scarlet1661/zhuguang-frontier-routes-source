"""Mount only the three new meshes on top of B. Reuse B's exact camera binary and before frames."""
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import combined_bundle, game, stage_meshes
from K01Bedding.client import photograph

BASE=LAB/"Automation/Evidence/K01BeddingStudy/turned-back-b"
OUT=BASE/"mattress-and-deck-r1"


def main():
    geo=game.read(OUT/"geometry.json")
    assert game.digest(OUT/"K01-Bunk-Mattress-Deck-R1.blend")==geo["blendSha256"]
    stage_meshes(OUT,"K01BunkSeatR1Cook","zzzzzzzzzzzzzzK01BunkSeatR1_774_P")
    native=game.read(OUT/"native-reopen.json")
    assert native==game.read(OUT/"native-import.json")
    assert {k:sum(v["lods"][0]["counts"]) for k,v in native.items()}=={k:v["triangles"] for k,v in geo["assets"].items()}
    bundle=combined_bundle(OUT,BASE)
    views=BASE/"player-views"
    build=game.read(views/"observer/build.json")
    binpath=views/"observer"/build["binary"]
    original=views/"shipping/1080"
    witness=game.read(original/"captures.json")
    folder=OUT/"shipping/1080"
    receipt=photograph(binpath,folder,bundle,1080,witness)
    photos={}
    updated=geo["assets"]["part_00147"]["triangles"]
    for before,after in zip(witness["samples"],receipt["samples"]):
        name=before["file"]
        assert before["seated"]==after["seated"]==False
        assert after["lockerParts"]=={**before["lockerParts"],"part_00147":updated}
        assert before["visible"]==after["visible"] and all(after["visible"].values())
        old=witness["images"][name]
        new=receipt["images"][name]
        assert old==game.digest(original/name) and old!=new
        photos[name]=dict(before=str((original/name).relative_to(LAB)),beforeSha256=old,
                          after=str((folder/name).relative_to(LAB)),afterSha256=new,
                          camera=after["cameraLocal"],rotation=after["rotation"],fov=after["fov"])
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,
               clientSha256=game.digest(binpath),nativeParts=list(native),photos=photos))
    print("Two player photographs",folder,flush=True)


if __name__=="__main__":
    main()
