"""Pair the furnished client's bunk header with its baseline and the user's reference crop."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from berth_postcard_review import FONT, STUDY, digest, read_view
from berth_fold_a_review import sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="The user's image of the fabric and centre mullion")
    reference = parser.parse_args().reference
    old = STUDY / "berth-header-plain-a/shipping"
    new = STUDY / "berth-header-fabric-continuous"
    out = new / "review"
    out.mkdir(exist_ok=True)
    pairs = {"selectedReference": {"filename": reference.name, "sha256": digest(reference)}}
    for folder, filename, h in (("upper/720", "upper-from-aisle.png", 720),
                                ("720", "aisle.png", 720), ("1080", "aisle.png", 1080)):
        before, a = read_view(old / folder, filename, h)
        after, b = read_view(new / "shipping" / folder, filename, h)
        assert a["camera"] == b["camera"] and a["client"] == b["client"] and a["sha256"] != b["sha256"]
        pairs[f"{folder}/{filename}"] = {"before": a, "after": b}
        if folder == "upper/720":
            # Keep the captured pixels at native resolution and retain the opening's full perimeter.
            cover = after.crop((45, 243, 801, 463))
            with Image.open(reference) as selected:
                board = Image.new("RGB", (780, 498), "#192023")
                ink = ImageDraw.Draw(board)
                font = ImageFont.truetype(FONT, 19)
                ink.text((12, 6), "你给的参考图 · 布面中央有一道竖条", font=font, fill="#f2f1ec")
                ink.text((12, 231), "修改后 · 隔离客户端 720p 原像素裁切", font=font, fill="#f2f1ec")
                board.paste(selected.convert("RGB"), (12, 39))
                board.paste(cover, (12, 266))
                board.save(out / "reference-and-shipping.png")
        if h == 1080:
            sheet([im.resize((896, 504), Image.Resampling.LANCZOS) for im in (before, after)],
                  ["调整前 · 浅色金属盖板", "调整后 · 整幅织物，保留左侧检修口"], out / "aisle-before-after.jpg")
    with Image.open(new / "grey/03-hatch-pull-and-cloth.png") as hatch, \
         Image.open(new / "grey/04-frame-end-from-side.png") as edge:
        sheet([hatch, edge], ["左侧检修盖与布面起边", "右端布边与外框 · 斜视灰模"], out / "frame-details.jpg")
    (out / "matched.json").write_text(json.dumps(pairs, indent=2, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    main()
