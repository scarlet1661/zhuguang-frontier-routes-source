"""Pair the actual PNGs and preserve their uncropped frame boundaries."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions/full-cabin"
after=root/"photographs"; before=root/"matched-before"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)
def sheet(target,cols,items,w):
    h=w*9//16; t=43; gap=5;rows=(len(items)+cols-1)//cols
    canvas=Image.new("RGB",(cols*(w+gap)-gap,rows*(h+t+gap)-gap),(21,26,26))
    d=ImageDraw.Draw(canvas)
    for i,(path,caption) in enumerate(items):
        x=(i%cols)*(w+gap);y=(i//cols)*(h+t+gap)
        im=Image.open(path).convert("RGB");assert im.width*9==im.height*16
        canvas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y+t))
        d.text((x+14,y+6),caption,font=font,fill=(235,232,215))
    canvas.save(root/target,quality=94,subsampling=0)

sheet("assembly-comparison.jpg",2,[(folder/(name+".png"),label+" · "+title) for name,title in
    [("entry-quarter","从过道看驾驶台"),("seat","从前方回看座椅"),("port-lining","左侧舱壁")]
    for folder,label in [(before,"改前"),(after,"改后")]],840)
sheet("around-the-seat.jpg",2,[(after/(name+".png"),title) for name,title in [
    ("crown","仰看顶板、灯具与回风口"),("starboard-lining","右侧通话器与可调出风口"),
    ("rear-door","回看驾驶舱门"),("heels","仪表下方的踏板与脚跟托台")]],900)
