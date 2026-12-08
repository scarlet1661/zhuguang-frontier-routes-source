"""Compare the horizontal lip and its short detached end in unretouched captures."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

evidence=Path(__file__).resolve().parents[2]/"Automation/Evidence"
out=evidence/"K01HullSkin949/review"
out.mkdir(parents=True,exist_ok=True)
photos=[]
metrics={}
cameras=[]
for rev in (948,949):
    root=evidence/f"K01HullSkin{rev}"
    key=Path(json.loads((root/"selected-assets.json").read_bytes())["directory"]).name
    folder=root/"shipping"/key/"1080"
    record=json.loads((folder/"captures.json").read_bytes())
    path=folder/"haven-glass.png"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==record["images"][path.name]
    cam=next(v for v in record["samples"] if v["file"]==path.name)
    cameras.append([cam[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight")])
    pic=Image.open(path).convert("RGB")
    photos.append(pic)
    lum=np.asarray(pic,dtype=float).mean(axis=2)
    # In this lighting a continuous slope shades from light to dark. A dark
    # notch which then turns light again is exactly the stripe in the crop.
    rebound=[]
    for x in range(1030,1140):
        y=round(484+(x-985)*.073)
        col=lum[y-3:y+7,x]
        rebound.append(float((col-np.minimum.accumulate(col)).max()))
    metrics[str(rev)]=dict(strongColumns=sum(v>=8 for v in rebound),
                           peakRebound=round(max(rebound),2),columns=len(rebound))
assert cameras[0]==cameras[1]
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
for filename,rect,size in [("upper-lip.png",(1016,471,1158,512),(426,123)),
                           ("boarding.png",(835,429,1320,624),(485,195))]:
    w,h=size
    board=Image.new("RGB",(w*2+6,h+36),(24,29,30))
    draw=ImageDraw.Draw(board)
    for i,pic in enumerate(photos):
        left=(w+6)*i
        draw.text((left+8,4),("改前  MAIN948","改后  MAIN949")[i],font=font,fill="white")
        board.paste(pic.crop(rect).resize(size,Image.Resampling.LANCZOS),(left,36))
    board.save(out/filename)
(out/"review.json").write_text(json.dumps(dict(rebound=metrics,camera=cameras[0]),indent=2))
print(metrics)
