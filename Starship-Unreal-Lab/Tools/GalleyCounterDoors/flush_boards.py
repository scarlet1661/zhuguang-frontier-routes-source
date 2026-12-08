"""Compose views from the actual galley captures without changing lighting or exposure."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets"
OUT = ROOT / "flush-drainboard"
BEFORE = ROOT / "closed-detail"
FONT = "C:/Windows/Fonts/msyh.ttc"


def compare(name, original, current, rect, magnification=1, *, output=OUT, labels=("修改前", "外沿贴合后")):
    with Image.open(original) as a, Image.open(current) as b:
        if a.size != b.size:
            raise ValueError(f"Capture sizes differ: {a.size}, {b.size}")
        crops = [im.crop(rect).convert("RGB") for im in (a, b)]
    width, height = crops[0].size
    size = (width * magnification, height * magnification)
    # Both views use the same original pixel rectangle and scale.
    sheet = Image.new("RGB", (size[0] * 2 + 12, size[1] + 48), "#171a1e")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 24)
    for i, (label, crop) in enumerate(zip(labels, crops)):
        x = i * (size[0] + 12)
        draw.text((x + 12, 6), label, font=font, fill="white")
        if magnification != 1:
            crop = crop.resize(size, Image.Resampling.NEAREST)
        sheet.paste(crop, (x, 48))
    sheet.save(output / name)


def shipping():
    old = BEFORE / "detail-camera/after/1080"
    new = OUT / "shipping/1080"
    compare("sink-matched.png", old / "drainboard.png", new / "drainboard.png",
            (780, 336, 1680, 702))
    compare("rim-matched.png", old / "drainboard.png", new / "drainboard.png",
            (1330, 546, 1660, 684), 2)
    compare("aisle-matched.png", BEFORE / "shipping/720/galley.png",
            OUT / "shipping/720/galley.png", (575, 305, 981, 467))


def gray(output=OUT, shots=(("installed-low", "装配 · 沿台面看"),
                           ("installed-top", "装配 · 俯看排水区"),
                           ("isolated-profile", "水槽单件 · 斜侧视"))):
    thumb = (510, 336)
    strip = Image.new("RGB", (3 * thumb[0] + 16, thumb[1] + 42), "#171a1e")
    draw = ImageDraw.Draw(strip)
    font = ImageFont.truetype(FONT, 19)
    for i, (file, label) in enumerate(shots):
        x = i * (thumb[0] + 8)
        with Image.open(output / "clay" / (file + ".png")) as im:
            strip.paste(im.convert("RGB").resize(thumb, Image.Resampling.LANCZOS), (x, 42))
        draw.text((x + 11, 6), label, font=font, fill="white")
    strip.save(output / "model-views.png")


if __name__ == "__main__":
    shipping()
    gray()
