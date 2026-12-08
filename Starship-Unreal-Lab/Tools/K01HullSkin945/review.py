"""Compare the two Shipping originals; keep the entire louvre and lid in the crop."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

evidence = Path(__file__).resolve().parents[2]/"Automation/Evidence"
out = evidence/"K01HullSkin945"
review = out/"review"
review.mkdir(exist_ok=True)
photos = []
samples = []
for folder in (evidence/"K01HullSkin944",out):
    selection = json.loads((folder/"selected-assets.json").read_bytes())
    capture = folder/"shipping"/Path(selection["directory"]).name/"1080"
    record = json.loads((capture/"captures.json").read_bytes())
    filename = "haven-glass.png"
    assert hashlib.sha256((capture/filename).read_bytes()).hexdigest()==record["images"][filename]
    photos.append(Image.open(capture/filename).convert("RGB"))
    samples.append(next(s for s in record["samples"] if s["file"]==filename))
assert all(s["vpWidth"]==1920 and s["vpHeight"]==1080 for s in samples)
for k in ("camera","rotation","fov","exposure","meshParts"):
    assert samples[0][k]==samples[1][k]
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
for name,rect,scale in (("boarding-whole",(347,347,1603,792),1),
                        ("boarding-lid",(435,478,834,624),2)):
    width,height=(rect[2]-rect[0])*scale,(rect[3]-rect[1])*scale
    board=Image.new("RGB",(width,(height+36)*2),(24,30,31))
    draw=ImageDraw.Draw(board)
    for i,(photo,label) in enumerate(zip(photos,("改前 · MAIN944","改后 · MAIN945"))):
        y=i*(height+36)
        draw.text((10,y+4),label,font=font,fill="white")
        crop=photo.crop(rect)
        if scale>1:
            crop=crop.resize((width,height),Image.Resampling.NEAREST)
        board.paste(crop,(0,y+36))
    board.save(review/(name+".png"))

delta=np.abs(np.asarray(photos[1],int)-np.asarray(photos[0],int)).max(axis=2)
metrics={}
for key,(x0,y0,x1,y1) in {"formerStroke":(724,498,796,514),"louvreSeam":(498,493,694,519),
                          "lidAndGasket":(724,537,796,607)}.items():
    block=delta[y0:y1,x0:x1]
    metrics[key]=dict(changedAbove8=int((block>8).sum()),pixels=int(block.size),peak=int(block.max()))
assert metrics["formerStroke"]["changedAbove8"]>0
(review/"comparison.json").write_text(json.dumps(metrics,indent=2))
print(metrics)
