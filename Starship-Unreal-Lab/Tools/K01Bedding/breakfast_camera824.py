"""Photograph only the revised breakfast from the proven 1080p bowl view."""
from pathlib import Path
import os
import shutil
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat
from breakfast_camera823 import OUT as PREVIOUS, PARTS, VIEWS, DESK, tablet, LAB, SEED, game
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope, packet

OUT = LAB / "Automation/Evidence/K01Breakfast824"
PHOTO = OUT / "photography"
BASE_PHOTO = PREVIOUS / "photography/after/1080"
VIEW = VIEWS[1]
ROUND = OUT.parent / "K01Breakfast825"
THICK = OUT.parent / "K01Breakfast826"


def observer():
    return tablet.observer((VIEW,), PARTS, PHOTO / "observer")


def capture(out=OUT):
    binary = observer()
    assert out in (OUT,ROUND,THICK)
    photo = out / "photography"
    prior = {OUT:PREVIOUS,ROUND:OUT,THICK:ROUND}[out]
    base_photo = BASE_PHOTO if out == OUT else prior / "photography/1080"
    name = VIEW[0]
    previous = game.read(base_photo / "captures.json")
    assert game.digest(base_photo / name) == previous["images"][name]
    if out != OUT:
        assert game.digest(binary) == previous["clientSha256"]
    old = next(r for r in previous["samples"] if r["file"] == name)
    actual = game.read(out / "native-reopen.json")[DESK]
    counts = dict(old["partTriangles"])
    counts[DESK] = sum(actual["lods"][0]["counts"])
    folder = photo / "1080"
    bundle = packet(prior / "mounted", out / "bundle", out / "mounted")
    pins = dict(camera=game.digest(binary), seed=game.digest(SEED), mount=game.digest(bundle/"files.json"),
                previous=previous["images"][name])
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        row, = metrics["samples"]
        assert row == dict(old, partTriangles=counts), row
    if not (folder / "captures.json").is_file():
        tablet.album.observe.exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, seed=SEED, base_version=821,
                     bundle_dir=bundle, height=1080, fixed_step=True, expected_images=[name], distribution_check=check)
        game.write(folder / "inputs.json",pins)
    result = game.read(folder / "captures.json")
    assert game.read(folder / "inputs.json") == pins and result["images"] == {name:game.digest(folder/name)}
    phase = game.read(folder / "phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("osInput","nativeWindow","personalSaveAccessed"))
    safety = game.read(folder / "client-safety.json")
    assert safety["windows"] == safety["endpoints"] == safety["exitCode"] == 0
    with Image.open(folder / name) as rendered:
        assert rendered.size == (1920,1080)
    pair = Image.new("RGB",(1920,590),"#202426")
    draw = ImageDraw.Draw(pair)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",27)
    for i,(path,label) in enumerate(((base_photo/name,"前版"),(folder/name,"本版"))):
        with Image.open(path) as frame:
            pair.paste(frame.convert("RGB").resize((960,540),Image.Resampling.LANCZOS),(960*i,50))
        draw.text((960*i+16,6),label,font=font,fill="white")
    pair.save(photo/"breakfast-close-pair.jpg",quality=95,subsampling=0)
    record = dict(before=str(base_photo/name),after=str(folder/name),beforeSHA=pins["previous"],
                  afterSHA=result["images"][name],camera=result["samples"][0],native=game.digest(out/"native-reopen.json"))
    if out == THICK:
        # Height changes preserve mesh topology and triangle counts. Read their
        # visible effect against two fixed references within the same frame.
        with Image.open(base_photo/name) as first, Image.open(folder/name) as second:
            diff = ImageChops.difference(first.convert("RGB"),second.convert("RGB"))
        regions = {"egg":(835,560,1395,955),"mug":(281,23,650,418),"riceBehindEgg":(1040,422,1334,551)}
        record["pixelMeanAbsoluteRGB"] = {k:dict(xyxy=box,mean=ImageStat.Stat(diff.crop(box)).mean)
                                          for k,box in regions.items()}
        mean = {k:sum(r["mean"])/3 for k,r in record["pixelMeanAbsoluteRGB"].items()}
        assert mean["egg"] > 2*max(mean["mug"],mean["riceBehindEgg"]),mean
        record["cumulativeContainers"] = game.read(bundle/"files.json")
        stage = game.read(out/"stage.json")
        record.update(changedCookedMesh=stage["cookPackages"],nativeMeshSHA=stage["reopenedMeshPackage"],
                      geometrySourceSHA=stage["authoredFBX"])
    game.write(photo/"matched.json",record)
    return folder / name


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    captures = {"capture":OUT,"capture825":ROUND,"capture826":THICK}
    out = captures.get(sys.argv[1],OUT)
    with background_scope(out / "photography",task="K01 isolated breakfast single 1080p close view"):
        if sys.argv[1] == "observer":
            print(observer(),flush=True)
        elif sys.argv[1] in captures:
            print(capture(out),flush=True)
        else:
            raise SystemExit("observer | capture | capture825 | capture826")
