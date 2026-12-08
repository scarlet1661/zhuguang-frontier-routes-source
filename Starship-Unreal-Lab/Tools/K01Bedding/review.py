"""Assemble the two matched Shipping comparisons and the neutral geometry sheet."""
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01BeddingStudy/turned-back-b"
FONT="C:/Windows/Fonts/msyh.ttc"


def font(size):
    return ImageFont.truetype(FONT,size)


def titled(canvas,x,y,source,title,width):
    draw=ImageDraw.Draw(canvas)
    draw.text((x,y+2),title,font=font(20),fill=(225,230,229))
    h=round(source.height*width/source.width)
    canvas.paste(source.resize((width,h),Image.Resampling.LANCZOS),(x,y+36))
    return h


def main():
    filenames=json.loads((OUT/"photo-review.json").read_bytes())["photos"]
    for height,key,box,label in (
        ("1080","bedside",(95,23,1850,493),"床边 · 枕套、翻角和床沿"),
        ("720","aisle",(0,355,402,720),"驾驶舱通道 · 左侧床尾"),
    ):
        spec=filenames[height]
        original,candidate=[LAB/spec[k] for k in ("before","after")]
        assert all(hashlib.sha256(path.read_bytes()).hexdigest()==spec[k+"Sha256"]
                   for path,k in zip((original,candidate),("before","after")))
        before,after=[Image.open(p).convert("RGB") for p in (original,candidate)]
        assert before.size==after.size and before.height==int(height)
        x0,y0,x1,y1=box
        width=1050 if key=="bedside" else 402
        h=round((y1-y0)*width/(x1-x0))
        if key=="bedside":
            board=Image.new("RGB",(width+28,(h+42)*2+20),(29,32,33))
            pos=[(14,4),(14,h+47)]
        else:
            board=Image.new("RGB",((width+14)*2+14,h+52),(29,32,33))
            pos=[(14,4),(width+28,4)]
        for (x,y),im,name in zip(pos,(before,after),("现装","B 翻角铺")):
            titled(board,x,y,im.crop(box),name+"   "+label,width)
        board.save(OUT/(key+"-comparison.jpg"),quality=94,subsampling=0)
        a,b=[np.asarray(im.crop(box),dtype=np.int16) for im in (before,after)]
        print(key,int((np.max(abs(a-b),axis=2)>16).sum()),"changed crop pixels")
    views=(("foot-oblique","床尾斜视"),("overhead","俯视 · 翻角范围"),("shoulder-reverse","枕侧斜视 · 缝边与折口"))
    studio=Image.new("RGB",(1508,346),(29,32,33))
    for i,(key,title) in enumerate(views):
        image=Image.open(OUT/"clay"/(key+".png")).convert("RGB")
        titled(studio,12+i*498,5,image,title,488)
    studio.save(OUT/"clay-views.jpg",quality=92,subsampling=0)


if __name__=="__main__":
    main()
