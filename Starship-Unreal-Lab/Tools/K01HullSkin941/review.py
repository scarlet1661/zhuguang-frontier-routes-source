"""Lay out matched Shipping originals for inspection. No grading, sharpening, or retouching."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01HullSkin941"
selected=Path(json.loads((out/"selected-assets.json").read_bytes())["directory"])
review=out/"review"
review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
base=out/"shipping-current/before/1080"
after=out/"shipping-current"/("after-"+selected.name)/"1080"
assert (after/"captures.json").is_file()
colour=(23,29,31)


def images(file,rect):
    return [Image.open(d/file).convert("RGB").crop(rect) for d in (base,after)]


def board(file,rect,target):
    a,b=images(file,rect)
    w,h=a.size
    ygap=37
    im=Image.new("RGB",(w,2*(h+ygap)+3),colour)
    draw=ImageDraw.Draw(im)
    for i,(v,t) in enumerate(zip((a,b),("改前   MAIN940","改后   MAIN941"))):
        y=i*(h+ygap+3)
        draw.text((12,y+5),t,font=font,fill=(230,232,224))
        im.paste(v,(0,y+ygap))
    im.save(review/target)


board("haven-glass.png",(347,347,1603,792),"boarding-comparison.png")
board("stern-whole.png",(322,347,1293,868),"stern-comparison.png")
a,b=images("haven-glass.png",(463,485,815,615))
c,d=images("stern-whole.png",(705,507,1048,660))
im=Image.new("RGB",(704,380),colour)
draw=ImageDraw.Draw(im)
for i,t in enumerate(("改前","改后")):
    draw.text((12+i*352,5),t,font=font,fill="white")
    im.paste((a,b)[i],(i*352,37))
    im.paste((c,d)[i],(i*352,190))
draw.text((10,351),"上   百叶金属收边、检修盖拉扣       下   米白喷口罩、灰绿肩盖",font=small,fill="white")
im.save(review/"detail-native.png")
