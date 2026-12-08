"""Lay out matched raw captures, with the platform crop at the same enlargement on both sides."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import numpy as np

evidence = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck959"
review = evidence/"review"
review.mkdir(exist_ok=True)
record = json.loads((evidence/"review-capture.json").read_bytes())
frames = [Image.open(record[k]).convert("RGB") for k in ("before","after")]
assert all(im.size == (1280,720) for im in frames)

def pair(images, labels, name, size):
    width, height = size
    canvas = Image.new("RGB",(width*2+24,height+45),"#1b2022")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    for i,(im,label) in enumerate(zip(images,labels)):
        x = 8+i*(width+8)
        draw.text((x,3),label,font=font,fill="#eef0ec")
        canvas.paste(im.resize(size,Image.Resampling.LANCZOS),(x,37))
    canvas.save(review/name)

titles = ["改前 · MAIN958","改后 · MAIN959 侧壁浅压槽"]
pair(frames,titles,"raising-full-pair.jpg",(768,432))
box=(130,346,526,488)
pair([im.crop(box) for im in frames],titles,"raising-detail-pair.png",(660,237))
pair([Image.open(review/n) for n in ("grey-top.png","grey-underside.png")],
     ["斜上 · 进货端与侧壁","斜下 · 槽端与底面"],"grey-pair.jpg",(600,308))
diff = np.asarray(ImageChops.difference(*frames)).max(axis=2)
# Near long face goes from (267,461) to (501,415).
mask = Image.new("1",frames[0].size)
ImageDraw.Draw(mask).polygon([(257,452),(498,400),(505,427),(270,471),(253,465)],fill=1)
pixels = diff[np.asarray(mask,dtype=bool)]
print("Side-wall crop: changed pixels with channel delta > 8:",int(np.count_nonzero(pixels>8)))

