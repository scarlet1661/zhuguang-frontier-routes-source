"""Pair the identical crops from both Shipping clients, retaining their original pixels."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HullSkin942"
selection=json.loads((out/"selected-assets.json").read_bytes())
dest=Path(selection["directory"])
prior=Path(selection["base"])
old=prior.parents[1]/"shipping-current"/("after-"+prior.name)/"1080"
new=out/"shipping"/dest.name/"1080"
labels=("改前 · MAIN941","改后 · MAIN942")
review=out/"review"
review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
stats={}
def pair(file):
    return [Image.open(p/file).convert("RGB") for p in (old,new)]
def board(file,rect,name):
    photos=[im.crop(rect) for im in pair(file)]
    w,h=photos[0].size
    board=Image.new("RGB",(w,2*(h+35)),(23,29,31))
    draw=ImageDraw.Draw(board)
    for i,im in enumerate(photos):
        y=i*(h+35)
        draw.text((10,y+3),labels[i],font=font,fill="white")
        board.paste(im,(0,y+35))
    board.save(review/name)
    diff=abs(np.asarray(photos[1],dtype=int)-np.asarray(photos[0],dtype=int)).max(axis=2)
    stats[name]=dict(pixelsOver8=int((diff>8).sum()),pixelsOver16=int((diff>16).sum()))
board("haven-glass.png",(347,347,1603,792),"boarding.png")
board("stern-whole.png",(322,347,1293,868),"stern.png")
rows=[("haven-glass.png",(450,413,830,610),"登船侧"),("stern-whole.png",(684,479,1064,680),"尾斜")]
w=380
board=Image.new("RGB",(w*2,sum(r[1][3]-r[1][1]+34 for r in rows)),(23,29,31))
draw=ImageDraw.Draw(board)
y=0
for file,rect,label in rows:
    for i,im in enumerate(pair(file)):
        draw.text((w*i+6,y+3),labels[i]+"   "+label,font=font,fill="white")
        board.paste(im.crop(rect),(w*i,y+34))
    y+=rect[3]-rect[1]+34
board.save(review/"detail.png")
regions={"haven-glass.png":{"louvre_edge":(310,334,475,406),"latch":(482,351,528,403)},
         "stern-whole.png":{"sage_cover":(588,330,687,385)}}
for file,items in regions.items():
    frames=[np.asarray(Image.open(folder/file).convert("RGB"),dtype=int)
            for folder in (old.parent/"720",new.parent/"720")]
    delta=abs(frames[1]-frames[0]).max(axis=2)
    for name,(x,y,right,bottom) in items.items():
        roi=delta[y:bottom,x:right]
        stats[name+"_720"]=dict(rect=[x,y,right,bottom],pixelsOver8=int((roi>8).sum()),pixelsOver16=int((roi>16).sum()))
(review/"delta.json").write_text(json.dumps(stats,indent=2))
