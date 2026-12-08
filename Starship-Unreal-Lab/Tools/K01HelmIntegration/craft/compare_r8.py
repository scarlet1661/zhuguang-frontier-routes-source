"""Compare full Shipping frames and matching native-pixel crops. No tone mapping."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def frame(path):
    with Image.open(path) as source:
        if source.size != (1920, 1080):
            raise ValueError(f"Expected 1080p at {path}, got {source.size}")
        return source.convert("RGB")


def board(output, title, pairs, width):
    heading = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
    caption = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    margin, gap = 14, 12
    panel_heights = [round(width * a.height / a.width) for _, a, _ in pairs]
    sheet = Image.new("RGB", (2 * width + 2 * margin + gap,
                              90 + sum(44 + h for h in panel_heights)), "#191f23")
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 8), title, font=heading, fill="#f0f1eb")
    draw.text((margin, 52), "改前 · 实机", font=caption, fill="#c5cfcb")
    draw.text((margin + width + gap, 52), "改后 · 实机", font=caption, fill="#d1dcd7")
    y = 89
    for (label, before, after), height in zip(pairs, panel_heights):
        draw.text((margin, y), label, font=caption, fill="#daddd7")
        y += 33
        for x, panel in ((margin, before), (margin + width + gap, after)):
            sheet.paste(ImageOps.contain(panel, (width, height), Image.Resampling.LANCZOS), (x, y))
        y += height + 11
    sheet.save(output, quality=95, subsampling=0)


def compare(base, candidate):
    original = json.loads((base / "before.json").read_text(encoding="utf-8-sig"))
    output = base / "comparisons"
    output.mkdir(exist_ok=True)

    def pair(label, name, crop=None):
        entry = original[name + ".png"]
        path = Path(entry["path"])
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Baseline capture changed: {path}")
        a, b = frame(path), frame(candidate / path.name)
        if crop:
            a, b = a.crop(crop), b.crop(crop)
        return label, a, b

    board(output / "helm-and-entry.jpg", "红隼驾驶舱 · 启明港",
          [pair("驾驶座", "pilot-workspace-clean"),
           pair("从入口看向椅背和左右侧台", "walk-in-clean")], 850)
    board(output / "installed-joints.jpg", "装配接头 · 同画幅局部",
          [pair("主屏遮光罩两端与风挡下沿", "pilot-workspace-clean", (240, 155, 1675, 545)),
           pair("侧台下沿、检修面和脚槽", "pilot-workspace-clean", (5, 664, 1040, 1080)),
           pair("肩带下方的椅背壳", "walk-in-clean", (488, 437, 1452, 1080))], 745)


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01HelmIntegration/craft-r8"
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, default=default)
    parser.add_argument("--after", type=Path)
    args = parser.parse_args()
    compare(args.directory, args.after or args.directory / "shipping/haven/1080")
