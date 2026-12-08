"""Side-by-side, unretouched crops from the same native boarding camera."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2]/"Automation/Evidence"
out = root/"K01HullSkin946/review"
out.mkdir(parents=True,exist_ok=True)
photos = []
samples = []
for rev in ("K01HullSkin945","K01HullSkin946"):
    base = root/rev
    key = Path(json.loads((base/"selected-assets.json").read_bytes())["directory"]).name
    folder = base/"shipping"/key/"1080"
    record = json.loads((folder/"captures.json").read_bytes())
    photo = folder/"haven-glass.png"
    assert hashlib.sha256(photo.read_bytes()).hexdigest()==record["images"][photo.name]
    photos.append(Image.open(photo).convert("RGB"))
    samples.append(next(s for s in record["samples"] if s["file"]==photo.name))
assert all(s["vpWidth"]==1920 and s["vpHeight"]==1080 for s in samples)
for field in ("camera","rotation","fov","exposure","meshParts"):
    assert samples[0][field]==samples[1][field]
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
for name,rect,scale,across in (("corner",(451,483,583,557),3,True),
                                ("boarding",(347,347,1603,792),1,False)):
    w,h = (rect[2]-rect[0])*scale,(rect[3]-rect[1])*scale
    board = Image.new("RGB",(2*w+8,h+38) if across else (w,2*(h+38)),(24,30,31))
    draw = ImageDraw.Draw(board)
    for i,(photo,label) in enumerate(zip(photos,("改前 · MAIN945","改后 · MAIN946"))):
        x,y = (i*(w+8),0) if across else (0,i*(h+38))
        draw.text((x+10,y+4),label,font=font,fill="white")
        board.paste(photo.crop(rect).resize((w,h),Image.Resampling.NEAREST),(x,y+38))
    board.save(out/(name+".png"))
delta = abs(np.asarray(photos[1],int)-np.asarray(photos[0],int)).max(axis=2)
areas = {"corner":(453,488,513,549),"serviceLid":(725,526,799,597),"railRight":(555,497,684,514)}
metrics = {}
for key,(x0,y0,x1,y1) in areas.items():
    d = delta[y0:y1,x0:x1]
    metrics[key] = {"above8":int((d>8).sum()),"peak":int(d.max()),"count":int(d.size)}
assert metrics["corner"]["above8"]>0
(out/"comparison.json").write_text(json.dumps(metrics,indent=2))
print(metrics)
