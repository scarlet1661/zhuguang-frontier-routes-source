from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck963"
info=json.loads((out/"captures.json").read_bytes())
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
def board(items,dest):
    w,h=items[0][1].size; full=Image.new("RGB",(2*w+8,h+38),"#202627")
    draw=ImageDraw.Draw(full)
    for i,(s,img) in enumerate(items):
        x=i*(w+8);draw.text((x+9,6),s,font=font,fill="#efeee8");full.paste(img,(x,38))
    full.save(out/"review"/dest,quality=95,subsampling=0)
for name in ("raising","load-rise"):
    board([(title,Image.open(Path(info[k])/(name+".png")).convert("RGB").crop((100,150,590,498)))
            for k,title in (("before","MAIN962 · 台面支座"),("after","MAIN963 · 外侧支座"))],name+".jpg")
board([(s,Image.open(out/"review"/(n+".png")).resize((525,278),Image.Resampling.LANCZOS)) for s,n in
       (("灰模 · 整台","grey-overall"),("灰模 · 侧壁连接","grey-joint"))],"grey.jpg")
