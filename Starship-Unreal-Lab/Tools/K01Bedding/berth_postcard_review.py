"""Compare the original keepsake and the port postcard at the two existing Shipping views."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from berth_lamp_c_review import STUDY
from service_wall_review import FONT, digest

STUDY_DIR = STUDY / "berth-postcard-c"
BEFORE = STUDY / "berth-reading-lamp-c/reference-fit/opal-calibrated/shipping-unique/after"
CROPS = {
    "aisle.png": ("aisle", (338, 59, 922, 417)),
    "pillow-lamp.png": ("pillow", (46, 513, 1100, 1009)),
}


def read_view(folder, file, height):
    image_path = folder / file
    receipt = json.loads((folder / "captures.json").read_bytes())
    checksum = digest(image_path)
    if not receipt["testOnly"] or checksum != receipt["images"][file]:
        raise ValueError(f"Capture receipt differs for {image_path}")
    sample = next(row for row in receipt["samples"] if row["file"] == file)
    camera = {key: sample[key] for key in ("cameraLocal", "targetLocal", "fov")}
    with Image.open(image_path) as frame:
        if frame.size != (height * 16 // 9, height):
            raise ValueError(f"Unexpected dimensions {image_path}")
        image = frame.convert("RGB")
    return image, {"source": image_path.relative_to(STUDY).as_posix(), "sha256": checksum,
                   "client": receipt["clientSha256"], "camera": camera}


def make_pair(old, new, outfile, name):
    width = min(old.width, 735)
    size = (width, round(width * old.height / old.width))
    canvas = Image.new("RGB", (2 * width + 32, size[1] + 55), "#172023")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, 20)
    for i, (photo, label) in enumerate([(old, "原相框"), (new, "C 明信片 · 薄边相框")]):
        x = 10 + i * (width + 12)
        draw.text((x, 8), name + "　｜　" + label, font=font, fill="#f0eee8")
        canvas.paste(photo.resize(size, Image.Resampling.LANCZOS), (x, 44))
    canvas.save(outfile, quality=95, subsampling=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("after", type=Path, help="Candidate capture folder containing resolution subdirectories")
    args = parser.parse_args()
    out = STUDY_DIR / "review"
    out.mkdir(exist_ok=True)
    receipt = {}
    for file, (key, box) in CROPS.items():
        label = "卧铺通道" if key == "aisle" else "枕边仰看"
        for height in (720, 1080):
            old, old_info = read_view(BEFORE / str(height), file, height)
            new, new_info = read_view((args.after / str(height)).resolve(), file, height)
            if (old_info["camera"] != new_info["camera"] or old_info["client"] != new_info["client"]
                    or old_info["sha256"] == new_info["sha256"]):
                raise ValueError(f"Identical captures or unmatched cameras for {key}, {height}")
            receipt[f"{key}-{height}"] = {"before": old_info, "after": new_info}
            if height == 1080:
                crop = new.crop(box)
                make_pair(old.crop(box), crop, out / f"{key}-pair.jpg", label)
                if key == "pillow":
                    crop.save(out / "pillow-native-crop.png")
    (out / "matched.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()

