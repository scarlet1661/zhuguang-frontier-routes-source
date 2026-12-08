"""Compare K-01 reading-lamp C with the original at two matched Shipping eyes."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from service_wall_review import FONT, card, digest


STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy"
LAMP = STUDY / "berth-reading-lamp-c"
CANDIDATE = LAMP / "convex-body"
OUT = CANDIDATE / "review"


def read_capture(path):
    meta = json.loads((path.parent / "captures.json").read_bytes())
    if not meta["testOnly"] or digest(path) != meta["images"][path.name]:
        raise ValueError(f"Invalid test capture or checksum at {path}")
    sample = next(s for s in meta["samples"] if s["file"] == path.name)
    pose = {k: sample[k] for k in ("cameraLocal", "targetLocal", "rotation", "fov") if k in sample}
    if "cameraLocal" not in pose or "fov" not in pose or not ("targetLocal" in pose or "rotation" in pose):
        raise ValueError(f"Missing documented camera at {path}")
    with Image.open(path) as frame:
        if frame.size != (1280, 720):
            raise ValueError(f"Unexpected frame size at {path}")
        rgb = frame.convert("RGB")
    return rgb, {"path": path.resolve().relative_to(STUDY).as_posix(),
                 "sha256": meta["images"][path.name], "camera": pose,
                 "clientSha256": meta["clientSha256"]}


def detail_pair(images, labels, dest, width):
    height = round(images[0].height * width / images[0].width)
    sheet = Image.new("RGB", (2 * width + 30, height + 48), "#182025")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 20)
    for i, im in enumerate(images):
        x = 10 + i * (width + 10)
        draw.text((x, 5), labels[i], font=font, fill="#f1f1ed")
        sheet.paste(im.resize((width, height), Image.Resampling.LANCZOS), (x, 36))
    sheet.save(dest, quality=96, subsampling=0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    receipt = {}
    for key, title, filename in (
        ("aisle", "从通道看卧铺", "aisle.png"),
        ("pillow", "从枕边看灯", "pillow-lamp.png"),
    ):
        a, old_info = read_capture(LAMP / "shipping/before/720" / filename)
        b, new_info = read_capture(CANDIDATE / "shipping/after/720" / filename)
        if (old_info["camera"] != new_info["camera"] or old_info["sha256"] == new_info["sha256"]
                or old_info["clientSha256"] != new_info["clientSha256"]):
            raise ValueError(f"Identical frames or unmatched cameras/clients in {key}")
        labels = [f"原长杆灯　｜　{title}", f"整体凸罩　｜　{title}"]
        card([a, b], labels, 1280, 10).save(OUT / f"{key}-pair.jpg", quality=95, subsampling=0)
        if key == "aisle":
            # The same area includes the clock, the complete original cantilever, and the wall mount.
            region = (245, 42, 601, 250)
            crop = [im.crop(region) for im in (a, b)]
            detail_pair(crop, labels, OUT / "aisle-detail.jpg", 534)
        receipt[key] = {"before": old_info, "after": new_info}
        previous = LAMP / "shipping/after-calibrated/720" / filename
        if key == "pillow" and previous.is_file():
            flat, flat_info = read_capture(previous)
            if flat_info["camera"] != new_info["camera"] or flat_info["clientSha256"] != new_info["clientSha256"]:
                raise ValueError("Unmatched prototype capture")
            # Fixed shipping crop encompasses both mounts, the opening and adjacent shelf.
            region = (481, 404, 806, 605)
            detail_pair([flat.crop(region), b.crop(region)],
                        ["上版　｜　底缘托唇", "本版　｜　整个灯罩凸出"],
                        OUT / "pillow-shape-comparison.jpg", 520)
            receipt[key]["previousPrototype"] = flat_info
    (OUT / "matched-captures.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
