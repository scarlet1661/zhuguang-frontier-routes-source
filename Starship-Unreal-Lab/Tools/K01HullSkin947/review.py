"""Compare native captures at matched exposure; no enhancement or simulated material."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

e=Path(__file__).resolve().parents[2]/"Automation/Evidence"
out=e/"K01HullSkin947/review"
out.mkdir(parents=True,exist_ok=True)
photos={}
for revision in (946,947):
    folder=e/("K01HullSkin"+str(revision))
    key=Path(json.loads((folder/"selected-assets.json").read_bytes())["directory"]).name
    folder=folder/"shipping"/key/"1080"
    record=json.loads((folder/"captures.json").read_bytes())
    for name in ("haven-glass","stern-whole"):
        file=folder/(name+".png")
        assert hashlib.sha256(file.read_bytes()).hexdigest()==record["images"][file.name]
        camera=next(x for x in record["samples"] if x["file"]==file.name)
        photos[revision,name]=(Image.open(file).convert("RGB"),camera)
for view in ("haven-glass","stern-whole"):
    for k in ("camera","rotation","exposure","fov","vpWidth","vpHeight"):
        assert photos[946,view][1][k]==photos[947,view][1][k]
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
labels=("改前 · MAIN946","改后 · MAIN947")
def board(view,rect,size,path):
    w,h=size
    canvas=Image.new("RGB",(w,(h+34)*2),(23,29,30))
    for i,rev in enumerate((946,947)):
        y=(h+34)*i
        pic=photos[rev,view][0].crop(rect)
        canvas.paste(pic.resize(size,Image.Resampling.LANCZOS),(0,y+34))
        ImageDraw.Draw(canvas).text((10,y+3),labels[i],font=font,fill="white")
    canvas.save(out/(path+".jpg"),quality=95,subsampling=0)
board("haven-glass",(350,347,1598,791),(1124,400),"boarding")
board("stern-whole",(340,365,1275,837),(935,472),"stern")
items=[("A  编号舷板","haven-glass",(976,490,1255,609)),
       ("B  尾部灰绿弧盖","stern-whole",(527,485,762,588)),
       ("C  门槛与近门护边","haven-glass",(812,585,1033,682))]
w=400;h=176
detail=Image.new("RGB",(2*w+5,len(items)*(h+34)),(23,29,30))
draw=ImageDraw.Draw(detail)
metrics={}
for row,(title,view,rect) in enumerate(items):
    pair=[]
    for n,rev in enumerate((946,947)):
        crop=photos[rev,view][0].crop(rect)
        pair.append(np.asarray(crop,dtype=int))
        scale=min(w/crop.width,h/crop.height)
        crop=crop.resize((round(scale*crop.width),round(scale*crop.height)),Image.Resampling.LANCZOS)
        x=n*(w+5);y=row*(h+34)
        detail.paste(crop,(x,y+34))
        draw.text((x+8,y+3),title+"   "+labels[n],font=font,fill="white")
    d=abs(pair[1]-pair[0]).max(axis=2)
    metrics[title]=dict(over8=int((d>8).sum()),peak=int(d.max()),pixels=int(d.size),mean=float(d.mean()))
detail.save(out/"details.png")
(out/"changes.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding="utf-8")
print(metrics)
