"""Match the original aisle photograph and show the same native-pixel detail below both frames."""
import argparse
import json

from PIL import Image, ImageDraw, ImageFont

from meal_handle_review import ROOT, matched, measure


def board(before_folder, after_folder, labels, filename):
    out = ROOT / after_folder / "review"
    out.mkdir(parents=True, exist_ok=True)
    photos = [matched(ROOT / folder / "shipping", 720, "meal-closed.png")
              for folder in (before_folder, after_folder)]
    before, after = photos
    assert before[1:3] == after[1:3]
    sheet = Image.new("RGB", (1344, 670), "#1c2224")
    label = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 21)
    caption = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
    pen = ImageDraw.Draw(sheet)
    detail = (196, 529, 836, 720)
    for x, title, (photo, _, _, _) in zip((20, 684), labels, photos):
        pen.text((x, 12), title, fill="#f0eee5", font=label)
        sheet.paste(photo.resize((640, 360), Image.Resampling.LANCZOS), (x, 50))
        pen.text((x, 429), "同帧局部  ·  原像素", fill="#c5c8c5", font=caption)
        sheet.paste(photo.crop(detail), (x, 462))
    sheet.save(out / (filename + ".png"))
    data = {"camera": before[1], "clientSha256": before[2],
            "beforeSha256": before[3], "afterSha256": after[3],
            "cushion": measure(before[0], after[0], (364, 560, 680, 720)),
            "tabletop": measure(before[0], after[0], (66, 298, 891, 460))}
    (out / (filename + ".json")).write_text(json.dumps(data, indent=2), encoding="utf8")
    print(json.dumps(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--round", action="store_true")
    variants.add_argument("--fine", action="store_true")
    args = parser.parse_args()
    if args.fine:
        board("handle-curve", "seat-b-fine", ("原坐垫", "B2  细织面料"), "aisle-before-after")
        board("seat-b-round", "seat-b-fine", ("B2  原面料", "B2  细织面料"), "aisle-textile")
    elif args.round:
        board("seat-b", "seat-b-round", ("上一版 B", "B2  圆润前缘"), "aisle-b-to-b2")
        board("handle-curve", "seat-b-round", ("原坐垫", "B2  圆润前缘"), "aisle-before-after")
    else:
        board("handle-curve", "seat-b", ("改前", "B 版坐垫"), "aisle-before-after")
