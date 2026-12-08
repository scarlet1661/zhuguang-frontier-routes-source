"""Photograph the right-hand bowl against the previously photographed tablet release."""
import os
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat
import duty_tablet_camera as tablet
from service_wall_b3_client import background_scope, packet
from galley_upper_client import use_host_shell
from wall_client import LAB, SEED, game

OUT = LAB / "Automation/Evidence/K01Breakfast823"
PHOTO = OUT / "photography"
BASE = tablet.album.NORMAL / "static.json"
RELEASE = tablet.OUT / "normal/static.json"
DESK, HOT = "part_00180", "part_00197"
PARTS = [DESK, HOT, *tablet.PARTS]
VIEWS = (tablet.VIEWS[0], ("breakfast-close.png", (176, 195, 125), (187, 229, 92), 48))


def capture(state, height=1080):
    patched = state == "after"
    binary = tablet.observer(VIEWS, PARTS, PHOTO / "observer")
    bundle = packet(tablet.OUT / "bundle", OUT / "bundle", OUT / "mounted") if patched else tablet.OUT / "bundle"
    destination = PHOTO / state / str(height)
    model = game.read(OUT / "native-reopen.json")[DESK] if patched else None
    stock = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b/seat-b-fine/native-reopen.json"
    desk_count = sum(model["lods"][0]["counts"] if patched else game.read(stock)["sectionTriangles"])
    previous = game.read(tablet.PHOTO / "after/1080/captures.json")["samples"][0]
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for row, (name, eye, aim, fov) in zip(metrics["samples"], VIEWS, strict=True):
            assert row["file"] == name and row["fov"] == fov
            assert row["renderEye"] == row["cameraLocal"] == "X=%.3f Y=%.3f Z=%.3f" % eye
            assert row["targetLocal"] == "X=%.3f Y=%.3f Z=%.3f" % aim
            assert not any(row[k] for k in ("ovenOpen", "fridgeOpen", "warmerOn"))
            triangles = row["partTriangles"]
            assert set(triangles) == set(PARTS) and triangles[DESK] == desk_count and triangles[HOT] > 0
            assert all(triangles[k] == v for k, v in previous["partTriangles"].items())
        if patched:
            before = game.read(PHOTO / "before/1080/captures.json")["samples"]
            for first, second in zip(before, metrics["samples"], strict=True):
                assert all(first[k] == second[k] for k in first if k != "partTriangles")
                assert all(first["partTriangles"][k] == second["partTriangles"][k] for k in PARTS if k != DESK)
    inputs = dict(base821=game.digest(BASE), mounted=game.digest(bundle / "files.json"),
                  ordinaryExecutable=game.read(BASE)["hashes"][game.exe.as_posix()], camera=game.digest(binary),
                  seed=game.digest(SEED))
    if not (destination / "captures.json").is_file():
        tablet.album.observe.exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=destination, seed=SEED, base_version=821,
                     bundle_dir=bundle, height=height, fixed_step=True, expected_images=[v[0] for v in VIEWS],
                     distribution_check=check)
        game.write(destination / "inputs.json", inputs)
    assert game.read(destination / "inputs.json") == inputs
    receipt = game.read(destination / "phase-110.json")
    check(receipt["presentationMetrics"])
    assert receipt["actualPackagedClient"] and not any(receipt[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safety = game.read(destination / "client-safety.json")
    assert safety["windows"] == safety["endpoints"] == safety["exitCode"] == 0
    shots = game.read(destination / "captures.json")
    assert shots["clientSha256"] == inputs["camera"]
    for name, sha in shots["images"].items():
        assert game.digest(destination / name) == sha
        with Image.open(destination / name) as image:
            assert image.size == (height*16//9, height)
    return shots


def review():
    before, after = (capture(state) for state in ("before", "after"))
    lower = capture("after", 720)
    base = game.read(BASE)["hashes"]
    tablet_delta = {"WayfarerCandidate/Content/Paks/"+k:v for k,v in game.read(tablet.OUT / "bundle/files.json").items()}
    final = game.read(RELEASE)
    expected = base | tablet_delta
    assert final["version"] == 822 and expected.keys() == final["hashes"].keys()
    changed = [k for k,v in expected.items() if final["hashes"][k] != v]
    assert changed == ["开始游玩.txt"], changed
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
    regions = {}
    for name, *view in VIEWS:
        board = Image.new("RGB", (1920, 590), "#202426")
        draw = ImageDraw.Draw(board)
        frames = []
        for i, (state, label) in enumerate((("before","MAIN822 · 原餐盘"),("after","隔离 A · 煎蛋饭"))):
            with Image.open(PHOTO / state / "1080" / name) as shot:
                frame = shot.convert("RGB")
            frames.append(frame)
            board.paste(frame.resize((960,540),Image.Resampling.LANCZOS), (960*i,50))
            draw.text((960*i+16,6), label, font=font, fill="white")
        board.save(PHOTO / (Path(name).stem+"-pair.jpg"), quality=95, subsampling=0)
        diff = ImageChops.difference(*frames)
        boxes = ({"leftGratin":(333,411,592,480), "tablet":(785,435,1035,534),
                  "mug":(1072,470,1138,536), "fork":(1063,538,1109,573),
                  "seat":(605,850,980,963), "bowlContents":(1169,514,1272,536)}
                 if name == VIEWS[0][0] else
                 {"mug":(279,20,645,425), "fork":(75,540,440,1001), "ceramicRim":(824,308,1160,355),
                  "bowlContents":(765,448,1380,805)})
        regions[name] = {}
        archive_diff = None
        if name == VIEWS[0][0]:
            archive = tablet.PHOTO / "after/1080" / name
            assert game.digest(archive) == game.read(archive.parent / "captures.json")["images"][name]
            with Image.open(archive) as earlier:
                archive_diff = ImageChops.difference(earlier.convert("RGB"),frames[0])
        for key, box in boxes.items():
            stat = ImageStat.Stat(diff.crop(box))
            regions[name][key] = dict(xyxy=box, meanAbsRGB=stat.mean, maxAbsRGB=[b for a,b in stat.extrema])
            if archive_diff is not None:
                regions[name][key]["archiveVsBeforeMeanAbsRGB"] = ImageStat.Stat(archive_diff.crop(box)).mean
    game.write(PHOTO / "matched.json", dict(before=before, after=after, after720=lower, baseline822=game.digest(RELEASE),
               base821PlusTabletMatchesAll822ExecutablesAndContent=True, updatedReadme=changed, neighbourRegions=regions))


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(PHOTO, task="K01 breakfast A, MAIN822 dining and bowl"):
        if sys.argv[1] == "review":
            review()
        elif sys.argv[1] in ("before", "after"):
            capture(sys.argv[1])
        else:
            raise SystemExit("before | after | review")
