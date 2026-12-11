"""Marked before / after sheets from the author views: same crop of both frames side by side, changed places boxed and numbered.

python alcove_compare.py <package dir>          (marks are read from source/alcove_marks.json; a row may name its two states with "modes")
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont

W = 760


def main():
    package = Path(sys.argv[1]).resolve()
    spec = json.loads((package / "source/alcove_marks.json").read_text(encoding="utf8"))
    src, out = package / "renders/clay", package / "renders/compare"
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
    head = Image.new("RGB", (2 * W + 12, 64), (24, 24, 24))
    draw = ImageDraw.Draw(head)
    draw.text((6, 4), spec["title"], font=small, fill=(255, 255, 255))
    draw.text((6, 32), spec["subtitle"], font=small, fill=(255, 200, 170))
    for sheet_name, rows in spec["sheets"].items():
        parts = [head]
        for row in rows:
            pair = []
            for mode in row.get("modes", ["before", "after"]):
                label = {"before": "改前（67B）", "after": "改后（候选，盖闭合）", "open": "改后（两侧盖翻开）"}[mode]
                img = Image.open(src / f"{row['view']}-{mode}.png").convert("RGB")
                box = row.get("crop") or [0, 0, *img.size]
                k = W / (box[2] - box[0])
                img = img.crop(box).resize((W, round((box[3] - box[1]) * k)), Image.LANCZOS)
                d = ImageDraw.Draw(img)
                for mark in row["marks"]:
                    x0, y0, x1, y1 = mark["box"]
                    r = [max(2, round((x0 - box[0]) * k)), max(2, round((y0 - box[1]) * k)), min(W - 3, round((x1 - box[0]) * k) - 1), min(img.height - 3, round((y1 - box[1]) * k) - 1)]
                    d.rectangle(r, outline=(255, 96, 32), width=3)
                    num = mark["note"].split(" ")[0]
                    d.rectangle([r[0], r[1], r[0] + 16 + 12 * len(num), r[1] + 28], fill=(255, 96, 32))
                    d.text((r[0] + 7, r[1]), num, font=font, fill=(0, 0, 0))
                d.rectangle([0, img.height - 30, 230, img.height], fill=(0, 0, 0))
                d.text((8, img.height - 28), label, font=small, fill=(255, 255, 255))
                pair.append(img)
            h = pair[0].height
            strip = Image.new("RGB", (2 * W + 12, h + 34 + 26 * len(row["marks"]) + 10), (24, 24, 24))
            d = ImageDraw.Draw(strip)
            d.text((6, 4), row["title"], font=font, fill=(255, 255, 255))
            strip.paste(pair[0], (0, 34))
            strip.paste(pair[1], (W + 12, 34))
            for i, mark in enumerate(row["marks"]):
                d.text((6, h + 38 + 26 * i), mark["note"], font=small, fill=(255, 200, 170))
            parts.append(strip)
        sheet = Image.new("RGB", (2 * W + 12, sum(p.height for p in parts)), (24, 24, 24))
        y = 0
        for p in parts:
            sheet.paste(p, (0, y))
            y += p.height
        sheet.save(out / f"{sheet_name}.jpg", quality=90)
        print("SHEET", sheet_name, sheet.size)


if __name__ == "__main__":
    main()
