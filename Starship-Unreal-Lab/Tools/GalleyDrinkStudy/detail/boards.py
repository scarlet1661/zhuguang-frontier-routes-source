"""Pair matching, unaltered Shipping pixels and keep the source frames accessible."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01GalleyDrinkStudy/cradles-b/detail-r1"
REVIEW = OUT / "review"
REVIEW.mkdir(exist_ok=True)
INK = (232, 234, 234)
PAPER = (32, 39, 41)
FONT = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)

def picture(path):
    with Image.open(path) as im:
        return im.convert("RGB")

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stack(frames, name):
    w, h = frames[0][1].size
    strip = 41
    output = Image.new("RGB", (w, 2 * (h + strip)), PAPER)
    pen = ImageDraw.Draw(output)
    for row, (label, im) in enumerate(frames):
        y = row * (strip + h)
        pen.text((15, y + 5), label, font=FONT, fill=INK)
        output.paste(im, (0, y + strip))
    output.save(REVIEW / name)

def read_json(path):
    return json.loads(path.read_bytes())

def grey_board():
    views = [
        ("assembled", "通道侧  ·  壶和杯的取用方向"),
        ("carafe", "壶盖、倒水口和握把的上下接头"),
        ("cup", "杯口俯视  ·  内壁、液面和杯柄"),
        ("empty-back", "从后上方看空卡座、滴水盘与出水管"),
    ]
    w, h = 800, 504
    output = Image.new("RGB", (w*2+10, (h+41)*2+10), PAPER)
    pen = ImageDraw.Draw(output)
    for i, (filename, label) in enumerate(views):
        im = picture(OUT / "clay" / (filename + ".png"))
        assert im.size == (w, h)
        x, y = (i % 2) * (w+10), (i // 2) * (h+51)
        pen.text((x+12, y+5), label, font=FONT, fill=INK)
        output.paste(im, (x, y+41))
    output.save(REVIEW / "grey-model.png")

def capture_boards():
    records = []
    for height in (720, 1080):
        for pose in ("galley", "galley-close"):
            paths = [OUT / "shipping" / phase / str(height) / (pose + ".png") for phase in ("before", "after")]
            before, after = [picture(path) for path in paths]
            assert before.size == after.size == (height*16//9, height)
            records.append(dict(pose=pose, resolution=height, before=str(paths[0]), after=str(paths[1]),
                                beforeSHA256=sha(paths[0]), afterSHA256=sha(paths[1])))
            if (height,pose)==(720,"galley"):
                box=(356,210,825,409)
                stack([("B 原版   |   720p 通道实拍",before),
                       ("B 精修   |   同一站位",after)],"720-full.png")
                stack([("B 原版   |   通道台面，原像素",before.crop(box)),
                       ("B 精修   |   同一位置",after.crop(box))],"720-counter.png")
            if (height,pose)==(1080,"galley-close"):
                box=(505,282,1420,833)
                stack([("B 原版   |   1080p 走近斜看，原像素",before.crop(box)),
                       ("B 精修   |   同一站位",after.crop(box))],"1080-close.png")
    return records

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["grey"]:
        grey_board()
    else:
        records=capture_boards()
        grey_board()
        geometry=read_json(OUT/"geometry.json")
        review=dict(status="isolated_shipping_only",geometrySHA256=sha(OUT/"geometry.json"),
                    renderSourceSHA256=sha(OUT/"K01-Galley-Drink-B-Detail.blend"),baseSHA256=geometry["baseBlendSHA256"],
                    nativeReopenSHA256=sha(OUT/"native-reopen.json"),captures=records,clearance=geometry["clearance"])
        (OUT/"review.json").write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding="utf8")
