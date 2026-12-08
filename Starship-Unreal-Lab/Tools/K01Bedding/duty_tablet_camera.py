"""Photograph the isolated duty tablet in the original MAIN821 view and at arm's length."""
import os
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

import living_photo821 as album
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope
from wall_client import LAB, SEED, game

OUT = LAB / "Automation/Evidence/K01DutyTablet822"
PHOTO = OUT / "photography"
VIEWS = (
    ("06-dining.png", (145, 24, 145), (233, 249, 80), 68),
    ("tablet-close.png", (248, 184, 141), (238, 239, 94), 58),
)
PARTS = ["part_%05d" % i for i in (193, 194, 1365, 1366, 1367, 1368, 1369, 1370)]


def observer(views=VIEWS, parts=PARTS, folder=PHOTO/"observer"):
    source = Path(album.__file__).with_name("living_photo821.inl").read_text("utf-8")
    start = source.index("            {TEXT(")
    end = source.index("        };", start)
    shots = "".join(
        '            {TEXT("%s"), {%d,%d,%d}, {%d,%d,%d}, %d.f, false, false},\n'
        % (name, *eye, *aim, fov) for name, eye, aim, fov in views
    )
    source = source[:start] + shots + source[end:]
    anchor = "            Name=View.File;"
    assert source.count(anchor) == 1
    ids = ",".join('TEXT("%s")' % key for key in parts)
    capture = '''
            auto Triangles=Make({});
            const TCHAR* Ids[]={PART_IDS};
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                for(const TCHAR* Id:Ids){
                    if(!It->ActorHasTag(FName(Id)))continue;
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    if(!Need(C && C->IsVisible() && !It->IsHidden() && C->GetStaticMesh()
                        && C->GetStaticMesh()->GetRenderData(),TEXT("visible tabletop component")))return Result(false);
                    Triangles->SetNumberField(Id,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
                }
            }
'''
    source = source.replace(anchor, capture.replace("PART_IDS", ids) + anchor)
    source = source.replace('{"file",Name}', '{"partTriangles",Triangles},{"file",Name}')
    return album.observer_client(folder, source)


def take(state):
    binary = observer()
    folder = PHOTO/state/"1080"
    patched = state == "after"
    bundle = OUT/"bundle" if patched else None
    source = album.OUT/"tour/1080"
    baseline = game.read(source/"captures.json")
    assert game.digest(source/VIEWS[0][0]) == baseline["images"][VIEWS[0][0]]
    original = next(sample for sample in baseline["samples"] if sample["file"] == VIEWS[0][0])
    inputs = {"base":game.digest(album.NORMAL/"static.json"), "camera":game.digest(binary),
              "seed":game.digest(SEED), "delta":game.digest(bundle/"files.json") if bundle else None}
    if patched:
        native = game.read(OUT/"native-reopen.json")
        expected = {key:sum(native[key]["lods"][0]["counts"]) for key in PARTS}

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        for row, (name, eye, aim, fov) in zip(metrics["samples"], VIEWS, strict=True):
            assert (row["file"], row["fov"]) == (name, fov)
            assert row["renderEye"] == row["cameraLocal"] == "X=%.3f Y=%.3f Z=%.3f" % eye
            assert row["targetLocal"] == "X=%.3f Y=%.3f Z=%.3f" % aim
            assert not any(row[k] for k in ("ovenOpen", "fridgeOpen", "warmerOn"))
            assert set(row["partTriangles"]) == set(PARTS) and min(row["partTriangles"].values()) > 0
            if patched:
                assert row["partTriangles"] == expected, (row["partTriangles"], expected)
        assert all(metrics["samples"][0][key] == original[key] for key in original)

    if not (folder/"captures.json").exists():
        album.observe.exterior.observe_stop_request()
        game.capture("Distribution725", binary=binary, folder=folder, height=1080,
                     seed=SEED, base_version=821, bundle_dir=bundle, base_content_only=not patched,
                     fixed_step=True, expected_images=[view[0] for view in VIEWS], distribution_check=check)
        game.write(folder/"inputs.json", inputs)
    assert game.read(folder/"inputs.json") == inputs
    phase = game.read(folder/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safety = game.read(folder/"client-safety.json")
    assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
    captures = game.read(folder/"captures.json")
    assert captures["clientSha256"] == inputs["camera"]
    for name, sha in captures["images"].items():
        assert game.digest(folder/name) == sha
        with Image.open(folder/name) as frame:
            assert frame.size == (1920,1080)
    return captures


def review():
    before, after = (take(state) for state in ("before", "after"))
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 26)
    for name, *view in VIEWS:
        board = Image.new("RGB", (1920, 594), "#1d2224")
        draw = ImageDraw.Draw(board)
        for i, (state, label) in enumerate((("before","MAIN821 · 记录夹板"),("after","隔离 B · 防摔值班平板"))):
            with Image.open(PHOTO/state/"1080"/name) as frame:
                board.paste(frame.convert("RGB").resize((960,540),Image.Resampling.LANCZOS),(i*960,54))
            draw.text((i*960+18,6),label,font=font,fill="#ffffff")
        assert before["images"][name] != after["images"][name]
        board.save(PHOTO/(Path(name).stem+"-pair.jpg"),quality=94,subsampling=0)
    dining = VIEWS[0][0]
    protected = {"hotPlateFood":(333,411,592,480), "cupPlateFork":(1075,464,1328,589)}
    comparisons = {}
    for label, a, b in (
            ("newBaselineVsArchive", album.OUT/"tour/1080"/dining, PHOTO/"before/1080"/dining),
            ("afterVsNewBaseline", PHOTO/"before/1080"/dining, PHOTO/"after/1080"/dining)):
        with Image.open(a) as first, Image.open(b) as second:
            diff = ImageChops.difference(first.convert("RGB"), second.convert("RGB"))
            samples = {}
            for part, box in protected.items():
                patch = diff.crop(box)
                stats = ImageStat.Stat(patch)
                samples[part] = {"regionXYXY":box, "meanAbsRGB_0_255":stats.mean,
                                 "maxAbsRGB_0_255":[int(high) for low,high in stats.extrema]}
            comparisons[label] = samples
    game.write(PHOTO/"matched.json", {"before":before, "after":after, "frozenBaseline":game.digest(album.NORMAL/"static.json"),
                                     "neighbourFrames":comparisons})


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(PHOTO,task="K01 isolated duty tablet photography"):
        mode = sys.argv[1]
        if mode in ("before", "after"):
            take(mode)
        elif mode == "review":
            review()
        else:
            raise SystemExit("before | after | review")
