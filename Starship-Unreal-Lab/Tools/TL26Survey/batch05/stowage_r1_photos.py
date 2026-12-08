"""Measure component brightness from untouched TL26 Shipping frames and make the R1 comparisons."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import review_images


LAB = Path(__file__).resolve().parents[3]
EVIDENCE = LAB / "Automation/Evidence"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1"
PACKAGE = ART / "candidate-b5-r1-entry-stowage"
BEFORE = EVIDENCE / "TL26Batch04Scope/shipping/before/720"
PRIOR = EVIDENCE / "TL26Batch05Entry/shipping/after/720"
OUT = EVIDENCE / "TL26Batch05EntryR1"
AFTER = OUT / "shipping/after/720"

sys.dont_write_bytecode = True
sys.path.insert(0, str(PACKAGE / "source"))
from b2_kit import Pieces
from w1_view import Cam, raster


def read(path):
    return json.loads(path.read_bytes())


def frame(folder, name):
    path = folder / (name + ".png")
    expected = read(folder / "capture.json")["images"][path.name]["sha256"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    with Image.open(path) as image:
        assert image.size == (1280, 720)
        return image.convert("RGB")


def on_surface(scene, view, image, regions):
    name = view["name"]
    hidden = ["SM_TL26_Glass"]
    if name == "r2-entry-tools":
        hidden.append("SM_TL26_ServiceDoor")
    transforms = {key: np.vstack([np.reshape(val, (3, 4)), [0, 0, 0, 1]])
                  for key, val in view.get("transforms", {}).items()}
    triangles, faces = scene.tris(~np.isin(scene.part, hidden), transforms)
    ids, _ = raster(Cam(view["eye"], view["target"], view["hfov"], 1280, 720), triangles, faces)
    luma = np.asarray(image.convert("L"))
    rgb = np.asarray(image)
    pixels = {}
    for label, (prefixes, zone) in regions.items():
        hit = np.char.startswith(scene.piece, prefixes[0])
        for prefix in prefixes[1:]:
            hit |= np.char.startswith(scene.piece, prefix)
        hit &= scene.part == "SM_TL26_Interior_Crew"
        if zone:
            hit &= scene.zone == zone
        mask = np.isin(ids, np.flatnonzero(hit))
        inside = np.asarray(Image.fromarray(mask.astype("uint8") * 255).filter(ImageFilter.MinFilter(3))) > 0
        lum = luma[inside]
        pixels[label] = {"projectedPx": int(mask.sum()), "interiorSamplePx": int(inside.sum()),
                         "medianL": int(np.median(lum)), "meanL": round(float(lum.mean()), 2),
                         "p90L": round(float(np.percentile(lum, 90)), 1),
                         "medianRGB": np.median(rgb[inside], axis=0).round().astype(int).tolist()}
    return pixels


def detail_sheet(images, review):
    crops = {"r2-entry-locker": (506, 31, 797, 315), "r2-entry-tools": (550, 233, 752, 598)}
    canvas = Image.new("RGB", (1000, 769), "#24292c")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for column, version in enumerate(("B4 基线", "B5 初稿", "B5 返修一")):
        x = 17 + column * 330
        draw.text((x, 11), version, font=font, fill="#eeeeea")
        for y, (name, box) in zip((49, 375), crops.items()):
            canvas.paste(images[name][column].crop(box), (x, y))
    draw.text((17, 337), "头盔托座与颈环", font=font, fill="#e2e4e1")
    draw.text((17, 740), "地质锤与取样铲　·　实拍局部，原大、原曝光", font=font, fill="#e2e4e1")
    canvas.save(review / "revision-original-pixels.png")


def main():
    review = OUT / "review"
    review.mkdir(parents=True, exist_ok=True)
    views = read(OUT / "after/inspection-plan.json")["shots"]
    scenes = [Pieces(pkg / "data/pieces.npz") for pkg in (ART / "candidate-b5-entry-stowage", PACKAGE)]
    regions = {
        "r2-entry-tools": {
            "rackLiner": (("tool_rack_spine", "tool_rack_flange", "tool_rack_arm", "tool_rack_tray"), None),
            "hammerHead": (("tool_hammer_head",), None), "scoopBlade": (("tool_scoop_blade",), None)},
        "r2-entry-locker": {
            "neckRing": (("suit_helmet_neck_ring",), None),
            "keeperBody": (("suit_locker_cradle_latch",), "ring"),
            "keeperPaddle": (("suit_locker_cradle_latch_paddle",), None)}
    }
    result = {}
    images = {}
    for view in views:
        name = view["name"]
        images[name] = [frame(folder, name) for folder in (BEFORE, PRIOR, AFTER)]
        result[name] = {}
        for version, scene, image in zip(("B5", "B5R1"), scenes, images[name][1:]):
            parts = regions[name].copy()
            if version == "B5" and "keeperBody" in parts:
                del parts["keeperBody"]
                del parts["keeperPaddle"]
                parts["oldYellowKeeper"] = (("suit_locker_cradle_latch",), "rail")
            if "rackLiner" in parts:
                prefixes,_ = parts["rackLiner"]
                parts["rackLiner"] = (prefixes, "liner" if version == "B5R1" else "console")
            result[name][version] = on_surface(scene, view, image, parts)
    detail_sheet(images, review)
    review_images.BEFORE, review_images.AFTER, review_images.OUTPUT = BEFORE, AFTER, review
    review_images.main()
    (review / "measured-visible-surfaces.json").write_text(json.dumps({
        "method": "Read untouched 720p Shipping pixels from the captured camera. Geometry projected at pixel centres identifies each region; trim a one-pixel border to reduce edge mixing. L is encoded 8-bit Pillow L, not physical lux. B5 images reused from disk.",
        "cameras": result}, indent=2) + "\n",encoding="utf8")


if __name__ == "__main__":
    main()

