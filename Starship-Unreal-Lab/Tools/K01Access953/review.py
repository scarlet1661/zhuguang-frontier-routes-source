"""Pair the same Shipping views, keeping original pixels for the stair joint."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

lab = Path(__file__).resolve().parents[2]
e = lab / "Automation/Evidence"
out = e / "K01Access953"
dst = out / "review"
dst.mkdir(exist_ok=True)
def read(path):
    return json.loads(path.read_bytes())

base = "20bae31ef1d5"
active = Path(read(out / "selected-assets.json")["directory"]).name
wide = [e / "K01HullSkin952/shipping" / base / "1080", out / "shipping" / active / "1080"]
near = [out / "detail/before" / base, out / "detail/after" / active]
camera = ("camera", "rotation", "fov", "exposure")
def same(a, b, fields):
    for field in fields:
        assert a[field] == b[field], field

a, b = [next(s for s in read(d / "phase-110.json")["presentationMetrics"]["samples"]
             if s["file"] == "haven-glass.png") for d in wide]
same(a, b, camera)
runs = [read(d / "verified.json")["samples"] for d in [*near, near[1] / "720"]]
for group in zip(*runs, strict=True):
    a, b, c = group
    for other in (b, c):
        same(a, other, (*camera, "file", "extension"))
        assert a["parts"].keys() == other["parts"].keys()
        for part in a["parts"]:
            same(a["parts"][part], other["parts"][part], ("location", "rotation", "scale", "collision"))

def board(name, sources, labels, crop=None, width=620):
    tiles = []
    for path in sources:
        with Image.open(path) as source:
            im = source.convert("RGB")
            if crop:
                im = im.crop(crop)
            im = im.resize((width, round(width * im.height / im.width)), Image.Resampling.LANCZOS)
            tiles.append(im)
    h = tiles[0].height
    canvas = Image.new("RGB", ((width+8)*len(tiles)+8, h+51), (25,30,32))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 21)
    for index, (tile, label) in enumerate(zip(tiles, labels, strict=True)):
        x = 8 + index*(width+8)
        draw.text((x+3,7), label, font=font, fill=(240,239,235))
        canvas.paste(tile,(x,43))
    canvas.save(dst / (name+".jpg"),quality=95,subsampling=0)

pair = ["MAIN952 · 改前", "MAIN953 · 改后"]
board("boarding-pair",[d/"haven-glass.png" for d in wide],pair,(330,340,1620,815),700)
board("hinge-pair",[d/"boarding-joint.png" for d in near],pair,(305,455,920,835),615)
board("travel",[near[1]/s for s in ["boarding-joint.png","turning.png","stowed.png"]],
      ["展开","收回途中","完全收回"],(70,230,1730,940),440)
board("grey",[dst/"grey-pair.png",dst/"grey-under.png"],["灰模 · 梯顶两侧","灰模 · 外侧耳板与横销"],width=530)
