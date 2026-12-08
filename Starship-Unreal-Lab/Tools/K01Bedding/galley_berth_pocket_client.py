"""Photograph the K-01 bedside pocket in the two established aisle views over MAIN809."""
import os
import shutil
import sys

from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope
from service_wall_client import LAB, SEED, STUDY, VIEWS, exterior, game

OUT = STUDY / "galley-berth-pocket-c"
RELEASE = LAB / "Automation/Evidence/K01Galley809/normal/static.json"
CAMERAS = {
    "galley": (VIEWS["galley"][0], STUDY / "galley-upper-locker-a/shipping/galley/after/720", "galley.png"),
    "berth": (STUDY / "berth-reading-lamp-c/observer", STUDY / "berth-reading-zone-b-pillow-joint/shipping/720", "aisle.png"),
}


def snapshots(state, target):
    rack = state == "board-rack"
    package = target / "bundle"
    stock = state == "before"
    for view, (observer, ledgers, _) in CAMERAS.items():
        if rack:
            if view != "galley":
                continue
            ledgers = OUT / "fitted/shipping/after/galley/720"
        build = game.read(observer / "build.json")
        binary = observer / build["binary"]
        reference = game.read(ledgers / "captures.json")
        assert build["hostRestored"] and build["sha256"] == reference["clientSha256"] == game.digest(binary)
        folder = target / "shipping" / ("before" if stock else "after") / view / "720"
        pins = dict(release=game.digest(RELEASE), seed=game.digest(SEED), observer=build["sha256"],
                    package=None if stock else game.digest(package / "files.json"))

        def same_camera(results):
            assert results["normalEntry"] and results["normalSessionUnchanged"] and results["passed"]
            for current, prior in zip(results["samples"],reference["samples"],strict=True):
                for key in ("file", "cameraLocal", "targetLocal", "rotation", "fov", "seated"):
                    if key in prior:
                        assert current[key] == prior[key], (view,key)

        if not (folder / "captures.json").exists():
            exterior.observe_stop_request()
            game.capture("Distribution725", binary=binary, folder=folder, height=720, fixed_step=True,
                         seed=SEED, base_version=809, base_content_only=stock, bundle_dir=None if stock else package,
                         expected_images=list(reference["images"]), distribution_check=same_camera)
            game.write(folder / "inputs.json", pins)
        assert game.read(folder / "inputs.json") == pins
        phase = game.read(folder / "phase-110.json")
        same_camera(phase["presentationMetrics"])
        assert phase["actualPackagedClient"] and not any(phase[key] for key in ("personalSaveAccessed","nativeWindow","osInput"))
        safe = game.read(folder / "client-safety.json")
        assert safe["windows"] == safe["endpoints"] == safe["exitCode"] == 0
        result = game.read(folder / "captures.json")
        assert all(game.digest(folder/file)==sha for file,sha in result["images"].items())
        print(state, view, result["images"], flush=True)


def compare(target=OUT):
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    review = target / "review"
    review.mkdir(parents=True,exist_ok=True)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
    details = []
    regions = {
        "galley": [("厨房左端挡水边",(138,263,394,455))],
        "berth": [("床头浅龛与挡唇",(58,401,314,593)),("床脚护板与门前地面",(868,381,1124,573))],
    }
    parts = Image.new("RGB",(3*268,2*227+24),"#232624")
    captions = ImageDraw.Draw(parts)
    next_column = 0
    for view, (_,_,name) in CAMERAS.items():
        images = []
        receipt = {}
        for state in ("before", "after"):
            folder = (OUT if state == "before" else target) / "shipping" / state / view / "720"
            src = folder / name
            digest = game.digest(src)
            assert digest == game.read(folder/"captures.json")["images"][name]
            with Image.open(src) as raw:
                assert raw.size == (1280,720)
                images.append(raw.convert("RGB"))
            receipt[state] = {"path":str(src),"sha256":digest}
        receipt["changedBox"] = ImageChops.difference(*images).getbbox()
        luma_delta = ImageChops.difference(images[0].convert("L"), images[1].convert("L"))
        receipt["pixelsLumaChangeAbove8"] = sum(luma_delta.histogram()[9:])
        print(view, receipt["changedBox"], receipt["pixelsLumaChangeAbove8"], flush=True)
        receipt["detailCrops"] = {}
        for title, box in regions[view]:
            histogram = luma_delta.crop(box).histogram()
            receipt["detailCrops"][title] = dict(box=box,lumaChangeAbove8=sum(histogram[9:]))
            x=5+next_column*268
            captions.text((x,2),title,font=font,fill="white")
            for i,frame in enumerate(images):
                y=29+i*224
                captions.text((x,y),"MAIN809" if not i else "C · 实拍",font=font,fill="#c9c8be")
                parts.paste(frame.crop(box),(x,y+25))
            next_column += 1
        canvas = Image.new("RGB",(1280,770),"#232624")
        draw = ImageDraw.Draw(canvas)
        for i,(title,picture) in enumerate(zip(("MAIN809  ·  现装","方案 C  ·  隔离客户端"),images)):
            draw.text((12,i*385+1),title,font=font,fill="white")
            canvas.paste(picture.resize((640,360),Image.Resampling.LANCZOS),(0,25+i*385))
            # Unscaled crop from the centre of work, next to its full screenshot.
            box = (640,360,1280,720) if view=="galley" else (0,360,640,720)
            canvas.paste(picture.crop(box),(640,25+i*385))
        canvas.save(review / (view+"-comparison.jpg"),quality=94,subsampling=0)
        details.append(dict(view=view,**receipt))
    parts.save(review / "three-details.png")
    game.write(review / "matched.json",dict(baseVersion=809,desktopInstalled=False,photos=details))


if __name__ == "__main__":
    option, = sys.argv[1:]
    if option in ("compare", "compare-fitted"):
        compare(OUT / "fitted" if option == "compare-fitted" else OUT)
    elif option in ("before","after","fitted","board-rack"):
        shell = shutil.which("pwsh.exe")
        if shell:
            os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
        use_host_shell()
        target = {"fitted": OUT / "fitted", "board-rack": OUT / "board-rack-b"}.get(option, OUT)
        with background_scope(target,task="K01 galley and berth isolated gameplay view"):
            snapshots(option, target)
    else:
        raise SystemExit("before | after | fitted | board-rack | compare | compare-fitted")
