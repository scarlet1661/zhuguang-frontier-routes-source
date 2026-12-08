"""Verify final delivery files and gate the real viewport flight separately."""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode=True
from package import DEST,OUT,HERE,E,guard,read,write,sha
import container_check
def archive():
    root=DEST/"Windows"
    static=read(OUT/"static.json")
    assert static["passed"] and static["root"]==str(root) and static["testOnly"]
    container_check.OUT=OUT
    toc,bulk,rows=container_check.list_container(root,"279")
    for p in (toc,bulk):assert sha(p)==static["hashes"][p.relative_to(root).as_posix()]
    flags=container_check.archived_config(root,"279")
    prior=read(E/"World278-20261101/container-review.json")
    refs=(*prior["archivedAssets"],*read(OUT/"native-assets.json"))
    items={}
    for rel in refs:
        matches=[r for r in rows if r["Filename"].endswith("/WayfarerCandidate/"+rel)]
        assert len(matches)==1 and matches[0]["ChunkType"]=="ExportBundleData",rel
        chunks=[r for r in rows if r["PackageId"]==matches[0]["PackageId"]]
        assert all(r["DeliveryType"]=="Installed" for r in chunks)
        size=sum(int(r["Size"]) for r in chunks)
        assert size>(65536 if "/Textures/" in rel else 0)
        items[rel]={"bytes":size,"chunks":[r["Hash"] for r in chunks]}
    assert len(items)==8
    write(OUT/"container-review.json",dict(verified=True,config=flags,assets=items,gpuVerified=False))
    print("Final archive has the star map and linked material plus the six accepted celestial assets.")
def graphics(size):
    assert read(OUT/"scene-r2/star279-reload.json")["passed"] and read(OUT/"container-review.json")["verified"]
    from preflight import measure
    if not measure():
        print("Player or GPU busy. No Shipping process or GPU fixture started.");return
    spec=importlib.util.spec_from_file_location("capture278",HERE.parent/"World278/render.py")
    capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
    capture.journey.OUT=OUT;capture.journey.paths=lambda:(None,DEST)
    for height in ([size] if size else [1080,720]):
        receipt=OUT/f"shipping-{height}.json"
        if not receipt.exists() or not read(receipt)["passed"]:capture.journey.run(height)
        capture.inspect(height,OUT,"MAIN279")

def receipt():
    phases=[read(OUT/"scene-r2"/("star279-"+p+".json")) for p in ("first","reload")]
    assert all(p["passed"] for p in phases)
    assert read(OUT/"container-review.json")["verified"]
    previous=read(OUT/"scene/star279-first.json")
    released=read(OUT/"cleanup.json")["removedBytes"]+read(OUT/"retired-r1.json")["bytes"]
    write(OUT/"review.json",dict(task="MAIN279",revision=2,candidate=str(DEST),status="packaged; native verification passed",
        legacyStarPoints=650,legacyRadiusMetres=[450.79,799.92],worldBodyBackgroundKm=100,inertialStarsKm=200,
        actualMaps="WayfarerPlay, two headless editor processes, same isolated campaign",runs=phases,
        firstAttemptDepthErrorCm=previous["maxDepthErrorCm"],config=read(OUT/"container-review.json")["config"]["flags"],
        gpuGate=read(OUT/"gpu-gate.json"),gpuVerified=False,graphicsClientStarted=False,
        currentPublicPreview=275,desktopUpdated=False,editorInstalled=False,personalSaveAccessed=False,
        temporaryProgramBytesRemoved=released,remaining=["1080p/720p actual pixel visibility through glass and in atmosphere, surface daylight, edge shimmer, quantized star contrast",
        "Review apparent rotation separately from translational motion and near-port parallax; deep-space stars have no translational parallax."],
        materialValidation="First reverse-reference query returned no result after authoring. Independent reopen verified the emissive graph input and actual atlas. Final container includes texture payload."))
if __name__=="__main__":
    if sys.argv[1]=="archive":archive()
    elif sys.argv[1]=="receipt":receipt()
    else:graphics(int(sys.argv[1]))
