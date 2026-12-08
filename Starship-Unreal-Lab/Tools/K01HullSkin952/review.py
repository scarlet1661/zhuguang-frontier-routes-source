"""Review the same 1080p Shipping eye point before and after flattening the side."""
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

e=Path(__file__).resolve().parents[2]/"Automation/Evidence"
out=e/"K01HullSkin952/review"
read=lambda p:json.loads(p.read_bytes())
frames=[]
camera=[]
levels=[]
for n in (950,952):
    case=e/f"K01HullSkin{n}"
    key=Path(read(case/"selected-assets.json")["directory"]).name
    folder=case/"shipping"/key/"1080"
    packet=read(folder/"captures.json")
    filename="haven-glass.png"
    image=folder/filename
    assert hashlib.sha256(image.read_bytes()).hexdigest()==packet["images"][filename]
    sample=next(s for s in packet["samples"] if s["file"]==filename)
    camera.append([sample[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight")])
    frame=Image.open(image).convert("RGB")
    frames.append(frame)
    luma=np.asarray(frame,dtype=float)@np.array([.2126,.7152,.0722])
    # Bare paint ahead of the number, clear of the port, lettering and stripe.
    med=np.median(luma[511:557,1130:1150],axis=1)
    levels.append(round(float(np.ptp(med)),2))
assert camera[0]==camera[1]
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
def stack(rows,name):
    w,h=rows[0][1].size
    result=Image.new("RGB",(w,len(rows)*(h+35)),(26,31,32))
    draw=ImageDraw.Draw(result)
    for i,(label,img) in enumerate(rows):
        y=i*(h+35)
        draw.text((12,y+3),label,fill="white",font=font)
        result.paste(img,(0,y+35))
    result.save(out/name)
for name,crop,dim in [("panel.png",(939,463,1268,604),(724,310)),
                      ("boarding.png",(273,285,1647,827),(960,379))]:
    stack([(label,frame.crop(crop).resize(dim,Image.Resampling.LANCZOS))
           for label,frame in zip(("MAIN950 · 改前实拍","MAIN952 · 压平后实拍"),frames)],name)
stack([("正侧 · 单件灰模",Image.open(out/"grey-side.png").convert("RGB")),
       ("斜侧 · 单件灰模",Image.open(out/"grey-quarter.png").convert("RGB"))],"grey.png")
(out/"comparison.json").write_text(json.dumps(dict(camera=camera[0],barePaintLumaRange=levels),indent=2))
print(levels)
