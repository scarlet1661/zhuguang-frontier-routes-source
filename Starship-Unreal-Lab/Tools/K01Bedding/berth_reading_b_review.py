"""Pair intact Shipping captures with the existing camera and the user's selected B design."""
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont

from berth_postcard_review import STUDY, read_view
from service_wall_review import FONT, digest

OUT = STUDY / "berth-reading-zone-b"
REVIEW = OUT / "review"
BEFORE = STUDY / "berth-header-fabric-continuous/shipping"
CONCEPT = STUDY / "berth-wall-composition-options/B-head-column.png"


def board(name, items, size):
    w, h = size
    canvas = Image.new("RGB", (w * 2 + 24, h + 44), (30, 35, 36))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, 19)
    for idx, (label, view) in enumerate(items):
        x = 8 + (w + 8) * idx
        draw.text((x, 6), label, fill=(235, 235, 230), font=font)
        canvas.paste(view.resize(size, Image.Resampling.LANCZOS), (x, 36))
    canvas.save(REVIEW / name, quality=94, subsampling=0)


def main():
    REVIEW.mkdir(exist_ok=True)
    checks = {}
    for height in (720, 1080):
        old, old_record = read_view(BEFORE / str(height), "aisle.png", height)
        new, new_record = read_view(OUT / "shipping" / str(height), "aisle.png", height)
        assert old_record["camera"] == new_record["camera"] and old_record["sha256"] != new_record["sha256"]
        checks[str(height)] = [old_record, new_record]
    board("aisle-before-after.jpg", [("改前 · 通道实拍", old), ("B 版 · 同机位实拍", new)], (800, 450))
    src = Image.open(CONCEPT).convert("RGB")
    box = (205, 65, 835, 473)
    def crop(view):
        return view.resize((1280, 720), Image.Resampling.LANCZOS).crop(box)
    board("concept-vs-client.jpg", [("选定的 B 方案 · 设计图", crop(src)),
                                     ("隔离客户端 · 同区域实拍", crop(new))], (630, 408))
    book, book_record = read_view(OUT / "shipping/detail-framed/1080", "book-niche.png", 1080)
    lamp, lamp_record = read_view(OUT / "shipping/detail-framed/1080", "reading-column.png", 1080)
    board("standing-details.jpg", [("床头立板与阅读灯 · 实拍", lamp),
                                   ("软靠背与嵌入书龛 · 实拍", book)], (768, 432))
    detail_pairs = {}
    for filename, key, title, actual, record in (
        ("reading-column.png", "column", "床头阅读灯", lamp, lamp_record),
        ("book-niche.png", "niche", "嵌入式书龛", book, book_record),
    ):
        prior, baseline = read_view(OUT / "before/detail-framed/1080", filename, 1080)
        assert baseline["camera"] == record["camera"] and baseline["client"] == record["client"]
        board(key + "-before-after.jpg", [("改前 · " + title, prior), ("B 版 · 同机位实拍", actual)],
              (768, 432))
        detail_pairs[key] = [baseline, record]
    board("clay-details.jpg", [("床头折板 · 灰模", Image.open(OUT / "grey/column.png")),
                               ("书龛止口与托板 · 灰模", Image.open(OUT / "grey/niche.png"))], (704, 384))
    (REVIEW / "sources.json").write_text(json.dumps(dict(aisle=checks, conceptSha256=digest(CONCEPT),
                                                      close=detail_pairs), indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
