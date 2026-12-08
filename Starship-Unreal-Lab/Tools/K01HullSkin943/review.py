"""Use only original Shipping pixels in both comparison plates, with identical crops per camera."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HullSkin943"
selection=json.loads((out/"selected-assets.json").read_bytes())
case=Path(selection["directory"])
prior=Path(selection["base"])
review=out/"review"
review.mkdir(exist_ok=True)
folders=(prior.parents[1]/"shipping"/prior.name,out/"shipping"/case.name)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
labels=("改前 · MAIN942","改后 · MAIN943")
back=(24,30,31)

def frames(cam,height):
    photos=[]
    for folder in folders:
        receipt=json.loads((folder/str(height)/"captures.json").read_bytes())
        assert cam in receipt["images"]
        photos.append(Image.open(folder/str(height)/cam).convert("RGB"))
    return photos

def compare(cam,rect,name):
    photos=[im.crop(rect) for im in frames(cam,1080)]
    width,height=photos[0].size
    board=Image.new("RGB",(width,2*(height+34)),back)
    draw=ImageDraw.Draw(board)
    for i,photo in enumerate(photos):
        y=i*(height+34)
        draw.text((10,y+3),labels[i],font=font,fill="white")
        board.paste(photo,(0,y+34))
    board.save(review/name)

compare("haven-glass.png",(347,347,1603,792),"boarding.png")
compare("stern-whole.png",(322,347,1293,868),"stern.png")
details=[("stern-whole.png",(830,491,1080,601),"尾斜 · 灰绿肩盖"),
         ("haven-glass.png",(465,495,715,612),"登船侧 · 百叶卷边")]
board=Image.new("RGB",(500,sum(rect[3]-rect[1]+33 for _,rect,_ in details)),back)
draw=ImageDraw.Draw(board)
y=0
for cam,rect,label in details:
    for i,im in enumerate(frames(cam,1080)):
        draw.text((i*250+5,y+3),labels[i][0:2]+"   "+label,font=font,fill="white")
        board.paste(im.crop(rect),(250*i,y+33))
    y+=rect[3]-rect[1]+33
board.save(review/"detail.png")

regions={"stern_cover":("stern-whole.png",[(593,356),(660,336),(680,348),(652,377)]),
         "boarding_cover":("haven-glass.png",[(375,313),(393,300),(493,299),(475,313)]),
         "rolled_edge":("haven-glass.png",[(310,334),(475,334),(475,405),(310,405)]),
         "nose_control":("haven-glass.png",[(670,340),(775,342),(775,381),(670,381)])}
stats={}
for name,(cam,poly) in regions.items():
    ims=frames(cam,720)
    roi=Image.new("1",ims[0].size)
    ImageDraw.Draw(roi).polygon(poly,fill=1)
    a,b=(np.asarray(im,dtype=int)[np.asarray(roi,dtype=bool)] for im in ims)
    diff=np.abs(a-b).max(axis=1)
    stats[name]=dict(pixels=len(diff),over8=int((diff>8).sum()),over16=int((diff>16).sum()),
                     average=round(float(diff.mean()),2))
(review/"delta.json").write_text(json.dumps(stats,indent=2))
