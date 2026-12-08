"""Assemble gameplay photos with matching crops; keep the unmodified frames beside them."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck961"
dest=out/"review";dest.mkdir(exist_ok=True)
info=json.loads((out/"captures.json").read_bytes());current=Path(info["folder"]);before=Path(info["before"])
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
def board(items,file):
    width=sum(im.width for _,im in items)+10*(len(items)-1)
    h=max(im.height for _,im in items)
    canvas=Image.new("RGB",(width,h+39),(24,29,30));draw=ImageDraw.Draw(canvas)
    x=0
    for title,im in items:
        draw.text((x+8,6),title,font=font,fill=(234,233,224));canvas.paste(im,(x,39));x+=im.width+10
    canvas.save(dest/(file+".jpg"),quality=95,subsampling=0)
def crop(path,box,size):
    im=Image.open(path).convert("RGB")
    return im.crop(box).resize(size,Image.Resampling.LANCZOS)
full=lambda p:Image.open(p).convert("RGB").resize((680,383),Image.Resampling.LANCZOS)
pair=[("改前 · MAIN960",before/"raising.png"),("B 版 · MAIN961",current/"original/raising.png")]
board([(label,full(path)) for label,path in pair],"raising-whole")
board([(label,crop(path,(139,344,516,490),(528,204))) for label,path in pair],"raising-detail")
board([(label,crop(current/"mouth"/file,(96,238,1014,475),(550,142))) for label,file in (("收好 · 两道胶唇合拢","seal-closed.png"),("伸出途中 · 搭板从胶唇间通过","wiping.png"))],"mouth-motion")
for fname in ("grey-stowed","grey-wiping"):
    if not (dest/(fname+".png")).exists():break
else:
    board([(title,Image.open(dest/(file+".png")).convert("RGB").resize((565,295),Image.Resampling.LANCZOS)) for title,file in (("灰模 · 收好，前斜","grey-stowed"),("灰模 · 伸出，另一侧","grey-wiping"))],"grey-pair")

