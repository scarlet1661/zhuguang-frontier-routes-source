"""Assemble review images from the two Shipping cameras and the neutral model views."""
from pathlib import Path
import hashlib
import json

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy/bedside-wall-b"
FONT = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
BACKGROUND = (24, 27, 29)


def panel(files, labels, destination, width, columns=1):
    with Image.open(files[0]) as first:
        height = round(first.height * width / first.width)
        original = first.size
    heading = 41
    gutter = 8
    rows = (len(files) + columns - 1) // columns
    board = Image.new("RGB", (columns * width + (columns - 1) * gutter,
                              rows * (height + heading) + (rows - 1) * gutter), BACKGROUND)
    draw = ImageDraw.Draw(board)
    for i, (path, label) in enumerate(zip(files, labels, strict=True)):
        x = i % columns * (width + gutter)
        y = i // columns * (height + heading + gutter)
        draw.text((x + 14, y + 5), label, font=FONT, fill=(238, 236, 230))
        with Image.open(path) as frame:
            assert frame.size == original, (path, frame.size, original)
            board.paste(frame.convert("RGB").resize((width, height), Image.Resampling.LANCZOS),
                        (x, y + heading))
    board.save(ROOT / destination, quality=93, subsampling=0, optimize=True)


def main():
    photos = {}
    for camera in ("aisle", "backrest-near"):
        for resolution in (720, 1080):
            paths = [ROOT / "shipping" / version / str(resolution) / (camera + ".png")
                     for version in ("before", "after")]
            for path in paths:
                with Image.open(path) as frame:
                    assert frame.size == (resolution * 16 // 9, resolution), path
                photos[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
            if resolution == (720 if camera == "aisle" else 1080):
                caption = "通道" if camera == "aisle" else "床前斜侧"
                panel(paths, [f"改前  ·  {caption}  ·  {resolution}p", f"B 版  ·  {caption}  ·  {resolution}p"],
                      camera + "-compare.jpg", 1120)
    clay = [ROOT / "clay" / (name + ".png")
            for name in ("aisle-oblique", "seam-and-welt", "rear-mounts")]
    panel(clay, ["灰模  ·  正面斜视", "灰模  ·  浅缝与包边", "灰模  ·  背部安装"],
          "clay-views.jpg", 490, columns=3)
    (ROOT / "photo-index.json").write_text(
        json.dumps(photos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
