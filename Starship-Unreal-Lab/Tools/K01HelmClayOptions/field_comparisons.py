"""Make directly comparable views from complete pixels of the two model renders."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
import json
import numpy as np

folder=Path(sys.argv[1])
baseline=folder.parent/"in-service"
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',25)
def pair(name,before,after,caption):
    width=1152
    height=width*9//16
    sheet=Image.new("RGB",(width*2+8,height+51),(23,30,31))
    d=ImageDraw.Draw(sheet)
    for i,(pic,title) in enumerate(((before,"改前"),(after,"本轮"))):
        with Image.open(pic) as im:
            if abs(im.width/im.height-16/9)>.004: raise ValueError(pic)
            sheet.paste(im.convert("RGB").resize((width,height),Image.Resampling.LANCZOS),(i*(width+8),51))
        d.text((i*(width+8)+13,8),title+"　·　"+caption,font=font,fill=(229,229,217))
    sheet.save(folder/(name+".jpg"),quality=94,subsampling=0)

for name,before,after,caption in [
    ("compare-pilot",baseline/"final/look-down.png",folder/"day/look-down.png","驾驶眼点低头"),
    ("compare-entry",baseline/"calibrated/entry-quarter.png",folder/"day/entry-quarter.png","从舱门看驾驶台"),
    ("compare-nav",folder/"before/nav-table.png",folder/"day/nav-table.png","右手导航台"),
    ("compare-port",baseline/"calibrated/left-hand.png",folder/"day/left-hand.png","左手油门台"),
    ("compare-harness",baseline/"final/harness.png",folder/"day/harness.png","肩带与靠垫"),
    ("compare-daybreak",folder/"before/daybreak.png",folder/"daybreak.png","同一片实景日出光"),
    ("compare-night",baseline/"berth-evening.png",folder/"berth-evening.png","泊位傍晚 · 椅后")]:
    pair(name,before,after,caption)

# Keep the dock and exposure identical and switch the hooded panel lamps
# alone. Both halves derive from the actual full-resolution camera images.
old=Image.open(folder/"before/berth-before-panel-lamps.png").convert("RGB")
new=Image.open(folder/"berth-evening.png").convert("RGB")
box=(1550,533,2130,1060)
sheet=Image.new("RGB",(2*(box[2]-box[0])+6,box[3]-box[1]+48),(23,30,31))
d=ImageDraw.Draw(sheet)
for i,(im,title) in enumerate(((old,"右台 · 檐下灯改前"),(new,"右台 · 檐下灯改后"))):
    x=i*(box[2]-box[0]+6)
    sheet.paste(im.crop(box),(x,48));d.text((x+12,6),title,font=font,fill=(230,231,222))
sheet.save(folder/"panel-wash-close.jpg",quality=96,subsampling=0)
evidence={}
for name,rect in (("left instrument shelf",(400,780,570,855)),("right instrument shelf",(1795,800,1860,830)),
                  ("outside door",(850,130,1050,210))):
    evidence[name]={"rect":rect,"beforeAfterMedianRGB":[list(map(int,np.median(np.array(im.crop(rect)),
                                   axis=(0,1)))) for im in (old,new)]}
(folder/"panel-wash-check.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")
