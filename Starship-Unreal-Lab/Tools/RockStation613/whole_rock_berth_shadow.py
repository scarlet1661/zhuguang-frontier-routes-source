"""Read matched Shipping berth frames and measure the same hull surfaces on both sides."""
import argparse
import hashlib
import io
import json
import statistics
from pathlib import Path

from PIL import Image


# All coordinates refer to the original 720p berth-wide frame, right/bottom exclusive.
REGIONS = {
    "roof": (618, 348, 635, 353),
    "aft_shoulder": (710, 341, 719, 347),
    "forward_cheek": (617, 361, 631, 367),
    "tank_control": (1174, 591, 1196, 609),
}


def scaled(rect, height):
    return tuple(round(value * height / 720) for value in rect)


def measure(index):
    pairs = json.loads(index.read_bytes())
    output = index.parent / "shadow-review"
    output.mkdir(exist_ok=True)
    report = {"mesh": pairs["sourceSHA"], "regions720": REGIONS, "frames": {}}
    for height in (720, 1080):
        pair = pairs["pairs"][f"berth-wide-{height}"]
        panels = []
        frame = {}
        for side in ("stock", "candidate"):
            data = Path(pair[side]).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != pair[side + "SHA"]:
                raise ValueError(f"Changed {height}p {side} frame")
            with Image.open(io.BytesIO(data)) as im:
                if im.size != (height * 16 // 9, height):
                    raise ValueError(f"Unexpected frame dimensions {im.size}")
                panels.append(im.convert("RGB").crop(scaled((480, 270, 800, 460), height)))
                gray = im.convert("L")
                frame[side] = {"sha256": digest, "medianL": {
                    name: statistics.median(gray.crop(scaled(rect, height)).tobytes())
                    for name, rect in REGIONS.items()
                }}
        width, rows = panels[0].size
        crop = Image.new("RGB", (2 * width, rows))
        crop.paste(panels[0], (0, 0))
        crop.paste(panels[1], (width, 0))
        crop.save(output / f"stock-candidate-{height}.png")
        report["frames"][str(height)] = frame
    (output / "measurements.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path)
    measure(parser.parse_args().pairs)
