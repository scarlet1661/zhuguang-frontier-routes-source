"""Pair native crops without rescaling and show complementary model views."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01LiftDeck957"
old=out.parent/"K01LiftDeck956"
review=out/"review"
def read(path):
    return json.loads(path.read_bytes())
def shipping(root):
    return root/"shipping"/Path(read(root/"selected-assets.json")["directory"]).name
reference,latest=shipping(old),shipping(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
def pair(images,labels,name):
    w,h=images[0].size
    board=Image.new("RGB",(2*w+24,h+45),(22,29,32))
    draw=ImageDraw.Draw(board)
    for j,(im,label) in enumerate(zip(images,labels)):
        x=8+j*(w+8)
        draw.text((x,5),label,font=font,fill="#f4f1e9")
        board.paste(im,(x,37))
    board.save(review/name,quality=95,subsampling=0)
results={}
for res,pose,rect,label,name in [
    ("1080","stair.png",(185,597,826,876),"落地","landed.jpg"),
    ("720","raising.png",(112,325,546,484),"升起途中","raising.jpg")]:
    ims=[]
    for base in (reference,latest):
        with Image.open(base/res/pose) as im:
            ims.append(im.convert("RGB").crop(rect))
    a,b=[np.asarray(i,dtype=int) for i in ims]
    diff=np.abs(a-b).max(2)
    count=int((diff>8).sum())
    assert count>500,(pose,count)
    results[pose]={"sourceRect":rect,"pixelsOver8":count}
    pair(ims,[f"MAIN956 · {label}",f"MAIN957 · {label}"],name)
pair([Image.open(review/("grey-"+angle+".png")).convert("RGB") for angle in ("top","underside")],
    ["斜上 · 托座让位与两侧边梁","斜下 · 外缘折边与连续底面"],"grey.jpg")
(review/"image-check.json").write_text(json.dumps(results,indent=2))
print(results)
