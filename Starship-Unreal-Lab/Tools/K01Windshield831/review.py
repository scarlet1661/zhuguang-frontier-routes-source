"""Present the selected whole-ship reference beside verified original-camera Shipping frames."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / "Automation/Evidence"
OLD = EVIDENCE / "K01ShellMatch830/shipping/after"
CASE = EVIDENCE / "K01Windshield831"
OUT = CASE / "review"
REFERENCE = EVIDENCE / "K01HullShellStudy/whole-assembly-study/no-exposed-hinges/boarding-side-clean.png"
VIEW = "haven-glass.png"
DETAIL = "windshield-close.png"
EYE = "pilot-eye.png"
NOSE = (1255, 455, 1557, 663)
NEAR_JUNCTIONS = (422, 230, 1698, 1080)


def text(path):
    return json.loads(path.read_bytes())


def picture(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def shipping(folder, name):
    data = text(folder / "captures.json")
    file = folder / name
    assert hashlib.sha256(file.read_bytes()).hexdigest() == data["images"][name], file
    sample = next(row for row in data["samples"] if row["file"] == name)
    return picture(file), {k: sample[k] for k in ("camera", "rotation", "fov", "exposure", "external")}


def plate(name, images, cell, cols=None):
    cols = cols or len(images)
    width, height = cell
    rows = (len(images) + cols - 1) // cols
    page = Image.new("RGB", (cols * width, rows * (height + 44)), (24, 28, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for i, (label, image) in enumerate(images):
        x = (i % cols) * width
        y = (i // cols) * (height + 44)
        pen.text((x + 11, y + 5), label, fill=(235, 235, 230), font=font)
        fit = min(width / image.width, height / image.height)
        crop = image.resize((round(image.width * fit), round(image.height * fit)), Image.Resampling.LANCZOS)
        page.paste(crop, (x + (width - crop.width) // 2, y + 40 + (height - crop.height) // 2))
    page.save(OUT / name, quality=96, subsampling=0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    reference = picture(REFERENCE).resize((1920, 1080), Image.Resampling.LANCZOS).crop(NOSE)
    results = {}
    for height in (720, 1080):
        before = CASE / "shipping/before" / str(height)
        after = CASE / "shipping/after" / str(height)
        for name in (VIEW, DETAIL, EYE):
            folder = OLD / str(height) if name == VIEW else before
            a, cam = shipping(folder, name)
            b, new_cam = shipping(after, name)
            assert cam == new_cam and a.size == b.size == (height * 16 // 9, height), name
            delta = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b, dtype=np.int16)).max(axis=2)
            results[f"{height}/{name}"] = dict(camera=cam,changedPixelsOver12=int((delta>12).sum()),
                before=str(folder / name),after=str(after / name))
            if name == EYE:
                width = a.width
                box = (width//4, round(.17*height), 3*width//4, round(.60*height))
                central = delta[box[1]:box[3], box[0]:box[2]]
                results[f"{height}/{name}"]["centerForwardView"] = dict(
                    pixels=list(box), maximumChannelDifference=int(central.max()),
                    pixelsOver12=int((central>12).sum()))
            if height != 1080:
                continue
            if name == VIEW:
                plate("boarding-selected-and-client.jpg", [
                    ("选定整船示意图　·　风挡", reference),
                    ("改前　·　MAIN830 实拍", a.crop(NOSE)),
                    ("本轮　·　隔离客户端实拍", b.crop(NOSE))], (520, 358))
            elif name == DETAIL:
                plate("forward-close-before-after.jpg", [
                    ("改前　·　前斜近景实拍，同框裁切", a.crop(NEAR_JUNCTIONS)),
                    ("本轮　·　前斜近景实拍，同框裁切", b.crop(NEAR_JUNCTIONS))], (1150, 766), 1)
            else:
                plate("pilot-before-after.jpg", [
                    ("改前　·　驾驶座正视", a), ("本轮　·　同一驾驶眼点", b)], (800, 450))
    (OUT / "camera-comparison.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
