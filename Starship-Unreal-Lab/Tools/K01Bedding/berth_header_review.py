"""Review the unmarked bunk fascia from the same cameras as the furnished fold-A berth."""
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat
from berth_postcard_review import read_view, STUDY, FONT
from berth_fold_a_review import sheet

BASE = STUDY / "berth-shelf-fold-a/shipping-r2"
OUT = STUDY / "berth-header-plain-a"


def grey_details(target):
    details = (
        ("01-wall-and-shelf.png", "整墙正视"),
        ("02-upper-access-joint.png", "斜看检修盖拼缝"),
        ("03-shelf-and-projection-lens.png", "书架末端与投镜"),
        ("04-quiet-fastener.png", "检修盖沉入式锁扣"),
    )
    board = Image.new("RGB", (1256, 728), "#182125")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype(FONT, 19)
    for i, (filename, label) in enumerate(details):
        x, y = (i % 2) * 622 + 8, (i // 2) * 360 + 8
        draw.text((x, y), label, fill="#f4f5f2", font=font)
        with Image.open(OUT / "grey" / filename) as model:
            model.thumbnail((614, 316), Image.Resampling.LANCZOS)
            board.paste(model, (x, y + 32))
    board.save(target, quality=94, subsampling=0)


def main():
    review = OUT/"review"
    review.mkdir(exist_ok=True)
    receipts = {}
    for folder,name,height in (("720","aisle.png",720),("1080","aisle.png",1080),
                               ("upper/720","upper-from-aisle.png",720),("upper/720","pillow-up.png",720)):
        old,source = read_view(BASE/folder,name,height)
        new,candidate = read_view(OUT/"shipping"/folder,name,height)
        assert source["camera"] == candidate["camera"]
        receipts[folder+"/"+name] = {"before":source,"after":candidate}
        if (height,name)==(720,"upper-from-aisle.png"):
            box = (0,200,840,556)
            sheet([im.crop(box) for im in (old,new)],
                  ["原版 · 生活区字牌和日志屏","无字 A 版 · 齐平检修盖和书架收口"],review/"fascia-pair.jpg")
        if (height,name)==(1080,"aisle.png"):
            # The cockpit wayfinding plate is a separate sign on the return wall.
            box = (1530,139,1773,207)
            delta = ImageChops.difference(old.crop(box),new.crop(box))
            receipts[folder+"/"+name]["rightCockpitSignMeanAbsoluteRGBChange8Bit"] = ImageStat.Stat(delta).mean
            sheet([im.resize((896,504),Image.Resampling.LANCZOS) for im in (old,new)],
                  ["原版 · 通道全景","无字 A 版 · 同一通道机位"],review/"aisle-pair.jpg")
    (review/"matched.json").write_text(json.dumps(receipts,indent=2,ensure_ascii=False),encoding="utf8")
    grey_details(review / "model-details.jpg")


if __name__=="__main__":
    main()
