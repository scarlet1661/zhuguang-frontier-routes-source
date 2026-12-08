"""Mount the bedding overlay in the existing player-height Shipping photo clients."""
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from GalleySinkA.client import EVIDENCE, SEED, combined_bundle, exterior, game, stage_meshes

OUT=EVIDENCE/"K01BeddingStudy/turned-back-b"
LOCKERS=EVIDENCE/"K01CabinLockers760"
CURTAIN=EVIDENCE/"K01BunkCurtainStudy/strap-a"


def photograph(binary, folder, packet, height, reference):
    names=[s["file"] for s in reference["samples"]]
    assert game.digest(binary)==reference["clientSha256"]
    if not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=packet,
                     height=height,seed=SEED,base_version=755,fixed_step=True,expected_images=names)
    result=game.read(folder/"captures.json")
    assert result["clientSha256"]==reference["clientSha256"]
    assert all(game.digest(folder/name)==sha for name,sha in result["images"].items())
    assert [s["file"] for s in result["samples"]]==names
    for new,old in zip(result["samples"],reference["samples"]):
        for field in ("cameraLocal","rotation","fov","labels"):
            assert new[field]==old[field],(new["file"],field)
    safe=game.read(folder/"client-safety.json")
    assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    return result


def main():
    geo=game.read(OUT/"geometry.json")
    assert game.digest(OUT/"K01-Bunk-TurnedBack-B.blend")==geo["blendSha256"]
    stage_meshes(OUT,"K01BeddingFoldBCook","zzzzzzzzzzzzzK01BeddingFoldB_773_P")
    native=game.read(OUT/"native-reopen.json")
    assert native==game.read(OUT/"native-import.json")
    assert {k:sum(v["lods"][0]["counts"]) for k,v in native.items()}=={k:v["triangles"] for k,v in geo["assets"].items()}
    packet=combined_bundle(OUT,LOCKERS)
    photos={}
    for parent,height,name,ref in (
        (CURTAIN,720,"aisle.png",CURTAIN/"upper-fall/shipping/after/720"),
        (LOCKERS,1080,"bunk.png",LOCKERS/"shipping/after/1080"),
    ):
        build=game.read(parent/"observer/build.json")
        binary=parent/"observer"/build["binary"]
        witness=game.read(ref/"captures.json")
        if height==720:
            # MAIN755's aisle had the old drawers. Match the reviewed MAIN760
            # drawers in our baseline as well, before measuring the bed change.
            ref=OUT/"shipping/before"/str(height)
            witness=photograph(binary,ref,LOCKERS/"review-bundle",height,witness)
        original=witness["images"][name]
        assert game.digest(ref/name)==original
        after=OUT/"shipping/after"/str(height)
        result=photograph(binary,after,packet,height,witness)
        assert original!=result["images"][name],name
        for a,b in zip(witness["samples"],result["samples"]):
            assert a==b,(a["file"],"camera or fixed scene state differs")
        photos[str(height)]={"before":str((ref/name).relative_to(LAB)),"beforeSha256":original,
                            "after":str((after/name).relative_to(LAB)),"afterSha256":result["images"][name]}
        print("Shipping",height,name,result["images"][name],flush=True)
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,seedSha256=game.digest(SEED),
                                            modelSha256=geo["blendSha256"],photos=photos))


if __name__=="__main__":
    main()
