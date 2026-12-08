"""Show exactly the same sensor crop from the two Shipping frames."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

evidence = Path(__file__).resolve().parents[2]/"Automation/Evidence"
out = evidence/"K01HullSkin948/review"
out.mkdir(parents=True, exist_ok=True)
camera_keys = ("camera","rotation","exposure","fov","vpWidth","vpHeight")
captures, cameras = [], []
for revision in (947,948):
    root = evidence/f"K01HullSkin{revision}"
    key = Path(json.loads((root/"selected-assets.json").read_bytes())["directory"]).name
    folder = root/"shipping"/key/"1080"
    png = folder/"haven-glass.png"
    sample = json.loads((folder/"captures.json").read_bytes())
    assert hashlib.sha256(png.read_bytes()).hexdigest()==sample["images"][png.name]
    cam = next(s for s in sample["samples"] if s["file"]==png.name)
    cameras.append([cam[k] for k in camera_keys])
    captures.append(Image.open(png).convert("RGB"))
assert cameras[0]==cameras[1]
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)

def compare(rect, size, filename):
    width, height = size
    board = Image.new("RGB",(2*width+8,height+36),(24,29,30))
    draw = ImageDraw.Draw(board)
    for i,pic in enumerate(captures):
        offset = i*(width+8)
        draw.text((offset+8,5),("改前  MAIN947","改后  MAIN948")[i],font=font,fill="white")
        board.paste(pic.crop(rect).resize(size,Image.Resampling.LANCZOS),(offset,36))
    board.save(out/filename)

compare((1100,473,1248,550),(444,231),"shoulder.png")
compare((834,427,1340,641),(506,214),"boarding.png")
pixels=[np.asarray(p,dtype=np.int16) for p in captures]
delta=abs(pixels[1]-pixels[0]).max(axis=-1)
rect=[1100,473,1248,550]
l,t,r,b=rect
inside=delta[t:b,l:r]
metrics=dict(crop=rect, mean=float(inside.mean()),over8=int((inside>8).sum()),
             peak=int(inside.max()),camera=cameras[0])
(out/"review.json").write_text(json.dumps(metrics,indent=2))
print(metrics)
