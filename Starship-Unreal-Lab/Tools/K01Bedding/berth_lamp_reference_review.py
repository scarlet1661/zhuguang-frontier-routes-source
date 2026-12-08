"""Place the chosen concept alongside the two photographed K-01 reading lamps."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

from berth_lamp_c_review import LAMP, STUDY, detail_pair, read_capture
from service_wall_review import FONT, digest


NEW = LAMP / "reference-fit"
OLD = LAMP / "convex-body"
OUT = NEW / "review"
CONCEPT = STUDY / "berth-reading-light-options/C-round-shield.png"


def matched(name, old_dir, new_dir):
    old, left = read_capture(old_dir / name)
    new, right = read_capture(new_dir / name)
    if (left["camera"] != right["camera"] or left["clientSha256"] != right["clientSha256"]
            or left["sha256"] == right["sha256"]):
        raise ValueError(f"Invalid same-camera comparison, {name}")
    return old, new, {"old": left, "new": right}


def median_rgb(image, x, y):
    return ImageStat.Stat(image.crop((x-2, y-2, x+3, y+3))).median


def main():
    OUT.mkdir(exist_ok=True)
    native = NEW / "opal-calibrated/shipping-unique"
    old, new, aisle_sources = matched("aisle.png", OLD / "shipping/after/720", native / "after/720")
    pillow_old, pillow_new, pillow_sources = matched(
        "pillow-lamp.png", OLD / "shipping/after/720", native / "after/720")
    with Image.open(CONCEPT) as im:
        concept = im.convert("RGB")

    # The concept used a cropped aisle frame. Frame each lamp at comparable scale;
    # keep all colour, exposure and geometry exactly as drawn or photographed.
    near = (365, 89, 475, 184)
    tiles = [concept.crop((548, 194, 1054, 631)), old.crop(near), new.crop(near)]
    captions = ["选定的 C 示意图", "上一版实拍", "本版实拍"]
    width, height = 360, 311
    sheet = Image.new("RGB", (3 * width + 40, height + 56), "#182025")
    draw = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(FONT, 22)
    for i, (tile, caption) in enumerate(zip(tiles, captions, strict=True)):
        x = 10 + i * (width + 10)
        draw.text((x, 6), caption, font=face, fill="#f1f1ed")
        sheet.paste(tile.resize((width, height), Image.Resampling.LANCZOS), (x, 43))
    sheet.save(OUT / "concept-and-shipping.jpg", quality=96, subsampling=0)
    region = (477, 402, 819, 610)
    detail_pair([pillow_old.crop(region), pillow_new.crop(region)],
                ["上版　｜　枕边仰视", "本版　｜　枕边仰视"], OUT / "pillow-detail.jpg", 513)
    receipt = {"concept": {"path": CONCEPT.relative_to(STUDY).as_posix(), "sha256": digest(CONCEPT)},
               "aisle": aisle_sources, "pillow": pillow_sources}
    first, _ = read_capture(NEW / "shipping/after/720/pillow-lamp.png")
    lens_xy = (657, 523)
    receipt["lensCalibration"] = {
        "pillowPixel": lens_xy, "sample": "5x5 median sRGB8",
        "firstPass": median_rgb(first, *lens_xy), "reviewed": median_rgb(pillow_new, *lens_xy),
    }
    # Keep this detail at its actual 1080p pixel size. The 720p pair above is
    # for comparison. This crop is for seeing the rim and the lamp's lower face.
    detail_path = native / "after/1080/pillow-lamp.png"
    detail_meta = json.loads((detail_path.parent / "captures.json").read_bytes())
    detail_hash = digest(detail_path)
    row = next(s for s in detail_meta["samples"] if s["file"] == detail_path.name)
    if (not detail_meta["testOnly"] or detail_hash != detail_meta["images"][detail_path.name]
            or detail_meta["clientSha256"] != pillow_sources["new"]["clientSha256"]
            or any(row[k] != v for k, v in pillow_sources["new"]["camera"].items())):
        raise ValueError("Unmatched 1080p pillow view")
    box = (683, 546, 1315, 893)
    with Image.open(detail_path) as im:
        if im.size != (1920, 1080):
            raise ValueError("Unexpected 1080p frame dimensions")
        im.crop(box).save(OUT / "pillow-native-detail.png")
    receipt["pillowDetail"] = {"source": detail_path.relative_to(STUDY).as_posix(),
                               "sha256": detail_hash, "crop": box}
    (OUT / "matched.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")


if __name__ == "__main__":
    main()
