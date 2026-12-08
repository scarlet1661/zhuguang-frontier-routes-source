"""Lay out same-camera Shipping frames and the three modelling views for review."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Automation/Evidence/K01BeddingStudy/living-service-wall-b"
REVIEW = OUT / "final-review"
FONT = "C:/Windows/Fonts/msyh.ttc"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def card(images, captions, width, gap):
    margin, label = 18, 40
    tiles = [im.convert("RGB").resize((width, round(im.height * width / im.width)),
                                      Image.Resampling.LANCZOS) for im in images]
    canvas = Image.new("RGB", (width + 2 * margin,
                               2 * margin + sum(im.height + label for im in tiles)
                               + gap * (len(tiles) - 1)), "#182025")
    draw = ImageDraw.Draw(canvas)
    face = ImageFont.truetype(FONT, 23)
    y = margin
    for tile, caption in zip(tiles, captions):
        draw.text((margin, y), caption, font=face, fill="#f1f1ed")
        y += label
        canvas.paste(tile, (margin, y))
        y += tile.height + gap
    return canvas


def compare(location, frame, title, filename):
    pics = [OUT / "shipping" / location / state / "720" / (frame + ".png")
            for state in ("before", "after-r2")]
    images = [Image.open(p).convert("RGB") for p in pics]
    if any(im.size != (1280, 720) for im in images):
        raise ValueError(f"unexpected Shipping resolution for {frame}")
    delta = np.max(np.abs(np.asarray(images[1], dtype=np.int16)
                          - np.asarray(images[0], dtype=np.int16)), axis=2)
    if not np.any(delta > 12):
        raise ValueError(f"no visible change for {frame}")
    card(images, [title + "　｜　原墙面", title + "　｜　横向设备带 B"],
         1280, 10).save(REVIEW / filename, quality=94, subsampling=0)
    result = {"before": "../" + pics[0].relative_to(OUT).as_posix(), "beforeSha256": digest(pics[0]),
              "after": "../" + pics[1].relative_to(OUT).as_posix(), "afterSha256": digest(pics[1]),
              "screenPixelsDifferentOver12Of255": int(np.count_nonzero(delta > 12))}
    areas = {"aisle": (357, 46, 412, 78), "galley": (1126, 86, 1184, 116)}
    if frame in areas:
        def strokes(im):
            grey = im.crop(areas[frame]).convert("L")
            return (np.array(grey.filter(ImageFilter.MaxFilter(7)), dtype=int)
                    - np.array(grey, dtype=int)) > 50
        original, final = map(strokes, images)
        assert np.count_nonzero(original) > 40
        overlap = np.count_nonzero(original & final) / np.count_nonzero(original)
        result["existingStencil"] = {"text": "K01 / 24　检修口",
                                     "region": list(areas[frame]),
                                     "originalInkPixels": int(original.sum()),
                                     "originalInkPresentInFinal": float(overlap)}
        if overlap < .88:
            raise AssertionError((frame, "existing lettering", result["existingStencil"]))
    return result


def main():
    clay_names = ["both-bays", "sink-step", "bed-side-end"]
    REVIEW.mkdir(exist_ok=True)
    clay = [Image.open(OUT / "r2-stock-face/clay" / (name + ".png")) for name in clay_names]
    card(clay, ["双侧墙体与带面　｜　分件灰模", "厨房至卧铺的升高段　｜　斜视",
                "卧铺端收边　｜　侧视"], 960, 10).save(
                    REVIEW / "wall-grey-angles.jpg", quality=93, subsampling=0)
    entries = {}
    for location, shot, title, filename in (
            ("berth", "aisle", "卧铺通道", "berth-before-after.jpg"),
            ("galley", "galley", "厨房通道", "galley-before-after.jpg"),
            ("berth", "backrest-near", "卧铺近景", "berth-near-before-after.jpg"),
            ("galley", "galley-close", "厨房近景", "galley-near-before-after.jpg")):
        entries[shot] = compare(location, shot, title, filename)
    (REVIEW / "frame-comparison.json").write_text(json.dumps(
        {"resolution": [1280, 720], "captures": entries},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def receipt():
    geometry = json.loads((OUT / "r2-stock-face/geometry.json").read_bytes())
    assets = geometry["assets"]
    sessions = {}
    for view in ("berth", "galley"):
        for variant in ("before", "after-r2"):
            log = OUT / "shipping" / view / variant / "720" / "client-safety.json"
            safe = json.loads(log.read_bytes())
            sessions[view + "-" + variant] = {key: safe[key] for key in ("windows","endpoints","exitCode")}
    (REVIEW / "review.json").write_text(json.dumps({
        "design": "B", "status": "isolated-client-review", "installed": False,
        "capture": "ordinary Shipping, fixed-step, 1280x720", "releaseBase": "MAIN786",
        "wholeWallModules": 8, "galleySplashbackPanels": 3,
        "assets": {name: row["triangles"] for name,row in assets.items()},
        "originalAssetTriangles": sum(r["sourceTriangles"] for r in assets.values()),
        "candidateTriangles": sum(r["triangles"] for r in assets.values()),
        "geometry": "../r2-stock-face/geometry.json", "nativeReopen": "../r2-stock-face/native-reopen.json",
        "sharedRailLowerZcm": geometry["railLowerZcm"], "railHeightCm": geometry["railHeightCm"],
        "sessions": sessions, "captureHashes": "frame-comparison.json",
        "baseline": "Frozen berth optics and flush galley cabinets mounted together for both states",
        "screens": ["berth-before-after.jpg","galley-before-after.jpg","berth-near-before-after.jpg",
                    "galley-near-before-after.jpg","wall-grey-angles.jpg"],
    }, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")


if __name__ == "__main__":
    main()
    receipt()
