"""Keep actual Shipping pixels at native size in before/after boards; label the separate clay views."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

EV = Path(__file__).resolve().parents[2] / "Automation/Evidence"
OUT = EV / "K01GalleyDrinkStudy/cradles-b"
BASE = EV / "K01CabinLockers760/shipping/after"
board = OUT / "review"
board.mkdir(exist_ok=True)
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
bg = (25,32,36)
ink = (236,240,239)

def load(path):
    with Image.open(path) as im:
        return im.convert("RGB")

def compare(rows, name):
    w, h = rows[0][1].size
    canvas = Image.new("RGB",(w,2*(h+39)),bg)
    pen = ImageDraw.Draw(canvas)
    for i,(label,im) in enumerate(rows):
        y = i*(h+39)
        pen.text((15,y+5),label,font=font,fill=ink)
        canvas.paste(im,(0,y+39))
    canvas.save(board/name)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

details = {}
for h in (720,1080):
    old = BASE / str(h) / "galley.png"
    new = OUT / "shipping" / str(h) / "galley.png"
    a,b = load(old),load(new)
    assert a.size==b.size==(h*16//9,h)
    x0,y0,x1,y1 = (379*h//720,221*h//720,819*h//720,400*h//720)
    ab = [i.crop((x0,y0,x1,y1)) for i in (a,b)]
    delta = np.max(np.abs(np.array(ab[0],dtype=np.int16)-np.array(ab[1],dtype=np.int16)),axis=2)
    stats = dict(baseline=str(old),candidate=str(new),baselineSHA256=digest(old),candidateSHA256=digest(new),
                 nativeSize=list(a.size),counterRegion=[x0,y0,x1,y1],pixelsChangedOver16=int((delta>16).sum()))
    assert stats["pixelsChangedOver16"] > 1500*h/720
    details[str(h)] = stats
    if h==720:
        compare([("原版  ·  720p 游戏实拍",a),("B  ·  720p 隔离客户端实拍",b)],"720-full.png")
    else:
        compare([("原版  ·  1080p 台面原像素",ab[0]),("B  ·  1080p 台面原像素",ab[1])],"1080-counter.png")

views = [("front","通道一侧"),("rear","背面和出水管固定座"),("empty","取走壶杯后的卡座、滴水盘"),("cup-detail","杯柄与取杯开口")]
plates = [(load(OUT/"clay"/(key+".png")),label) for key,label in views]
w,h=plates[0][0].size
canvas=Image.new("RGB",(w*2+8,(h+37)*2+8),bg)
pen=ImageDraw.Draw(canvas)
for i,(im,label) in enumerate(plates):
    x,y=(i%2)*(w+8),(i//2)*(h+45)
    pen.text((x+12,y+6),label,font=small,fill=ink)
    canvas.paste(im,(x,y+37))
canvas.save(board/"grey-model.png")
(OUT/"review.json").write_text(json.dumps(dict(captures=details,
    meshBuild=digest(OUT/"geometry.json"),native=digest(OUT/"native-reopen.json"),
    renderSource=digest(OUT/"K01-Galley-Drink-B.blend")),indent=2,ensure_ascii=False),encoding="utf8")
