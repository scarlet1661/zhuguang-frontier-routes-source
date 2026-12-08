from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
e=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck960"
r=json.loads((e/"review-capture.json").read_bytes())
d=Path(r["folder"])
dst=e/"review"
def sheet(path,items,box,width):
    frames=[]
    for file,label in items:
        im=Image.open(file).convert("RGB")
        if box:im=im.crop(box)
        im=im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
        frames.append((im,label))
    out=Image.new("RGB",((width+8)*len(frames)+8,frames[0][0].height+52),"#1a2023")
    draw=ImageDraw.Draw(out);font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    for i,(im,label) in enumerate(frames):
        x=8+i*(width+8);draw.text((x+4,6),label,font=font,fill="#ebefec");out.paste(im,(x,43))
    out.save(dst/path)
before=Path(r["baseline"])
sheet("raising-full.jpg",[(before,"MAIN959 · 原机位"),(d/"raising.png","MAIN960 · 同机位同高度")],None,720)
sheet("raising-pair.jpg",[(before,"MAIN959 · 固定斜槽"),(d/"raising.png","MAIN960 · 水平货台")],(115,324,539,493),620)
sheet("transfer.jpg",[(d/"ground.png","① 落地搭板伸出"),(d/"load-closed.png","② 载货停稳，搭板入槽"),(d/"load-rise.png","③ 带货起升")],(25,152,566,575),470)
sheet("grey-pair.jpg",[(dst/"grey-open.png","展开 · 踏面与外置搭板"),(dst/"grey-stowed.png","收回 · 进货端开口与侧壁")],None,540)

